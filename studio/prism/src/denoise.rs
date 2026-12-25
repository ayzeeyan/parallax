//! Open Image Denoise, loaded from the installed Blender so nothing is vendored.
use libloading::os::windows::{LOAD_WITH_ALTERED_SEARCH_PATH, Library, Symbol};
use std::ffi::{CStr, CString, c_char, c_int, c_void};
use std::path::Path;

type Ptr = *mut c_void;

pub struct Denoiser {
    lib: Library,
    device: Ptr,
    buffer: Ptr,
    pub shared: *mut f32,
    filters: Vec<Ptr>,
    pub name: &'static str,
}

macro_rules! call {
    ($lib:expr, $name:literal, fn($($t:ty),*) $(-> $r:ty)?, $($a:expr),*) => {{
        let f: Symbol<unsafe extern "C" fn($($t),*) $(-> $r)?> = unsafe { $lib.get(concat!($name, "\0").as_bytes()) }
            .expect(concat!("missing ", $name));
        unsafe { f($($a),*) }
    }};
}

impl Denoiser {
    /// One float4 buffer holds color, albedo, normal and the result, one after another.
    pub fn new(folder: &Path, width: usize, height: usize, accurate: bool) -> Result<Self, String> {
        let path = folder.join("OpenImageDenoise.dll");
        // Device modules resolve their own dependencies (TBB, SYCL) through PATH.
        let search = std::env::var_os("PATH").unwrap_or_default();
        let search = std::env::join_paths(std::iter::once(folder.to_owned()).chain(std::env::split_paths(&search)));
        unsafe { std::env::set_var("PATH", search.map_err(|e| e.to_string())?) };
        let lib = unsafe { Library::load_with_flags(&path, LOAD_WITH_ALTERED_SEARCH_PATH) }.map_err(|e| e.to_string())?;
        for (kind, name) in [(2, "sycl"), (1, "cpu")] {
            let device = call!(lib, "oidnNewDevice", fn(c_int) -> Ptr, kind);
            if device.is_null() {
                println!("Denoiser {name} missing: {:?}", Self::error(&lib, device));
                continue;
            }
            call!(lib, "oidnCommitDevice", fn(Ptr), device);
            if let Some(e) = Self::error(&lib, device) {
                println!("Denoiser {name} unavailable: {e}");
                continue;
            }
            let bytes = width * height * 16 * 4;
            let buffer = call!(lib, "oidnNewBufferWithStorage", fn(Ptr, usize, c_int) -> Ptr, device, bytes, 1);
            let shared = call!(lib, "oidnGetBufferData", fn(Ptr) -> Ptr, buffer) as *mut f32;
            if shared.is_null() {
                return Err(Self::error(&lib, device).unwrap_or("no shared buffer".into()));
            }
            let mut me = Self { lib, device, buffer, shared, filters: vec![], name };
            let filter = |images: &[(&str, usize)], flags: &[&str], quality: c_int| {
                let f = call!(me.lib, "oidnNewFilter", fn(Ptr, *const c_char) -> Ptr, me.device, c"RT".as_ptr());
                for (label, slot) in images {
                    let label = CString::new(*label).unwrap();
                    call!(
                        me.lib,
                        "oidnSetFilterImage",
                        fn(Ptr, *const c_char, Ptr, c_int, usize, usize, usize, usize, usize),
                        f,
                        label.as_ptr(),
                        me.buffer,
                        3,
                        width,
                        height,
                        slot * width * height * 16,
                        16,
                        0
                    );
                }
                for flag in flags {
                    let flag = CString::new(*flag).unwrap();
                    call!(me.lib, "oidnSetFilterBool", fn(Ptr, *const c_char, bool), f, flag.as_ptr(), true);
                }
                call!(me.lib, "oidnSetFilterInt", fn(Ptr, *const c_char, c_int), f, c"quality".as_ptr(), quality);
                call!(me.lib, "oidnCommitFilter", fn(Ptr), f);
                f
            };
            // Defocus and motion make the guides noisy too. Left alone, that noise reappears in the
            // picture, so both are always cleaned first. Only the network size changes.
            const FAST: c_int = 4;
            const HIGH: c_int = 6;
            let guide = if accurate { HIGH } else { FAST };
            let main = [("color", 0), ("albedo", 1), ("normal", 2), ("output", 3)];
            me.filters = vec![
                filter(&[("albedo", 1), ("output", 1)], &[], guide),
                filter(&[("normal", 2), ("output", 2)], &[], guide),
                filter(&main, &["hdr", "cleanAux"], HIGH),
            ];
            return match Self::error(&me.lib, me.device) {
                Some(e) => Err(e),
                None => Ok(me),
            };
        }
        Err("no denoising device".into())
    }

    fn error(lib: &Library, device: Ptr) -> Option<String> {
        let mut text: *const c_char = std::ptr::null();
        let code = call!(lib, "oidnGetDeviceError", fn(Ptr, *mut *const c_char) -> c_int, device, &mut text);
        (code != 0).then(|| unsafe { CStr::from_ptr(text) }.to_string_lossy().into_owned())
    }

    pub fn run(&self) {
        for f in &self.filters {
            call!(self.lib, "oidnExecuteFilter", fn(Ptr), *f);
        }
        if let Some(e) = Self::error(&self.lib, self.device) {
            panic!("denoiser: {e}");
        }
    }
}
