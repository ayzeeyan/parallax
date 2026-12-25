//! Lens glow, view transform and lossless output. Runs on the CPU while the GPU traces ahead.
use rayon::prelude::*;
use std::{fs::File, io::BufWriter, path::Path};

pub struct Look {
    pub lut: Vec<f32>,
    pub n: usize,
    pub threshold: f32,
    pub strength: f32,
    pub size: f32,
    pub grain: f32,
    pub vignette: f32,
}

type Rgb = [f32; 3];

/// Soft veil around highlights, built from successively halved images.
fn bloom(src: &[Rgb], w: usize, h: usize, look: &Look) -> Vec<Rgb> {
    let mut levels: Vec<(usize, usize, Vec<Rgb>)> = vec![];
    let bright = |c: Rgb| {
        let m = c[0].max(c[1]).max(c[2]).min(60.);
        let k = (m - look.threshold).max(0.) / c[0].max(c[1]).max(c[2]).max(1e-6);
        c.map(|x| x * k)
    };
    let count = (3. + 9. * look.size).round() as usize;
    for k in 0..count {
        let (pw, ph) = if k == 0 { (w, h) } else { (levels[k - 1].0, levels[k - 1].1) };
        let (nw, nh) = (pw.div_ceil(2), ph.div_ceil(2));
        if nw < 4 || nh < 4 {
            break;
        }
        let mut next = vec![[0f32; 3]; nw * nh];
        let parent = if k == 0 { src } else { &levels[k - 1].2[..] };
        next.par_chunks_mut(nw).enumerate().for_each(|(y, row)| {
            for (x, out) in row.iter_mut().enumerate() {
                let mut sum = [0f32; 3];
                for (j, wy) in [(-1i32, 1.), (0, 3.), (1, 3.), (2, 1.)] {
                    let sy = (2 * y as i32 + j).clamp(0, ph as i32 - 1) as usize;
                    for (i, wx) in [(-1i32, 1.), (0, 3.), (1, 3.), (2, 1.)] {
                        let sx = (2 * x as i32 + i).clamp(0, pw as i32 - 1) as usize;
                        let c = parent[sy * pw + sx];
                        let c = if k == 0 { bright(c) } else { c };
                        for q in 0..3 {
                            sum[q] += c[q] * wx * wy / 64.;
                        }
                    }
                }
                *out = sum;
            }
        });
        levels.push((nw, nh, next));
    }
    // Rebuild from the widest level, giving each scale an equal share.
    let share = 1. / levels.len() as f32;
    let (mut cw, mut ch, mut up) = levels.pop().unwrap();
    up.par_iter_mut().for_each(|c| *c = c.map(|x| x * share));
    while let Some((lw, lh, mut level)) = levels.pop() {
        level.par_chunks_mut(lw).enumerate().for_each(|(y, row)| {
            for (x, out) in row.iter_mut().enumerate() {
                let c = sample(&up, cw, ch, x, y);
                for q in 0..3 {
                    out[q] = out[q] * share + c[q];
                }
            }
        });
        (cw, ch, up) = (lw, lh, level);
    }
    let mut full = vec![[0f32; 3]; w * h];
    full.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        for (x, out) in row.iter_mut().enumerate() {
            *out = sample(&up, cw, ch, x, y);
        }
    });
    full
}

fn sample(img: &[Rgb], w: usize, h: usize, x: usize, y: usize) -> Rgb {
    let fx = (x as f32 * 0.5 - 0.25).clamp(0., w as f32 - 1.);
    let fy = (y as f32 * 0.5 - 0.25).clamp(0., h as f32 - 1.);
    let (x0, y0) = (fx as usize, fy as usize);
    let (x1, y1) = ((x0 + 1).min(w - 1), (y0 + 1).min(h - 1));
    let (tx, ty) = (fx - x0 as f32, fy - y0 as f32);
    std::array::from_fn(|q| {
        let a = img[y0 * w + x0][q] * (1. - tx) + img[y0 * w + x1][q] * tx;
        let b = img[y1 * w + x0][q] * (1. - tx) + img[y1 * w + x1][q] * tx;
        a * (1. - ty) + b * ty
    })
}

fn hash(mut x: u32) -> f32 {
    x = (x ^ (x >> 16)).wrapping_mul(0x7feb352d);
    x = (x ^ (x >> 15)).wrapping_mul(0x846ca68b);
    (x ^ (x >> 16)) as f32 / u32::MAX as f32
}

impl Look {
    fn view(&self, c: Rgb) -> Rgb {
        let n = self.n;
        let at = c.map(|x| (((x.max(0.) + 0.000244140625).log2() + 12.) / 20.).clamp(0., 1.) * (n - 1) as f32);
        let i = at.map(|x| (x as usize).min(n - 2));
        let f: Rgb = std::array::from_fn(|q| at[q] - i[q] as f32);
        let mut out = [0f32; 3];
        for corner in 0..8usize {
            let o = [corner & 1, corner >> 1 & 1, corner >> 2];
            let w: f32 = (0..3).map(|q| if o[q] == 1 { f[q] } else { 1. - f[q] }).product();
            let k = 3 * ((i[2] + o[2]) * n * n + (i[1] + o[1]) * n + i[0] + o[0]);
            for q in 0..3 {
                out[q] += w * self.lut[k + q];
            }
        }
        out
    }

    /// Scene-linear float4 pixels in, display-ready 16-bit RGB PNG out.
    pub fn save(&self, pixels: &[f32], w: usize, h: usize, frame: u32, path: &Path) {
        let src: Vec<Rgb> = pixels.par_chunks_exact(4).map(|p| [p[0], p[1], p[2]]).collect();
        let glow = (self.strength > 0.).then(|| bloom(&src, w, h, self));
        let mut raw = vec![0u8; w * h * 6];
        raw.par_chunks_mut(w * 6).enumerate().for_each(|(y, row)| {
            for x in 0..w {
                let i = y * w + x;
                let mut c = src[i];
                if let Some(g) = &glow {
                    for q in 0..3 {
                        c[q] += g[i][q] * self.strength;
                    }
                }
                if self.vignette > 0. {
                    let dx = (x as f32 / w as f32 - 0.5) * 2.;
                    let dy = (y as f32 / h as f32 - 0.5) * 2.;
                    let k = 1. - self.vignette * (0.35 * dx * dx + 0.65 * dy * dy).powf(1.4);
                    c = c.map(|v| v * k);
                }
                let mut d = self.view(c);
                if self.grain > 0. {
                    let seed = (i as u32).wrapping_mul(31).wrapping_add(frame.wrapping_mul(7919));
                    let noise = hash(seed) + hash(seed ^ 0x5bd1e995) - 1.;
                    let luma = 0.2126 * d[0] + 0.7152 * d[1] + 0.0722 * d[2];
                    let amount = self.grain * (0.35 + 2.6 * luma * (1. - luma));
                    d = d.map(|v| v + noise * amount);
                }
                for q in 0..3 {
                    let v = (d[q].clamp(0., 1.) * 65535. + 0.5) as u16;
                    row[6 * x + 2 * q..6 * x + 2 * q + 2].copy_from_slice(&v.to_be_bytes());
                }
            }
        });
        let mut png = png::Encoder::new(BufWriter::new(File::create(path).unwrap()), w as u32, h as u32);
        png.set_color(png::ColorType::Rgb);
        png.set_depth(png::BitDepth::Sixteen);
        png.set_compression(png::Compression::Fast);
        let mut writer = png.write_header().unwrap();
        writer.write_image_data(&raw).unwrap();
        writer.finish().unwrap();
    }
}
