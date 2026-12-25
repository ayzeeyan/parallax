//! Sharing the machine. Nothing here changes a pixel, only how hard and how continuously we work.
//! Every setting applies to this process alone. No system power, driver or timeout setting is touched.
use serde_json::Value;
use std::path::PathBuf;
use std::time::{Duration, Instant};

pub struct Workload {
    /// Horizontal strips per sample. More strips mean shorter GPU jobs.
    pub bands: usize,
    /// Idle time after each GPU job, as a fraction of that job.
    pub rest: f64,
    threads: usize,
    priority: String,
    /// Physical memory in MiB that should stay free for other programs.
    reserve: u64,
    pause: Option<PathBuf>,
}

impl Workload {
    pub fn new(v: &Value) -> Self {
        Self {
            bands: v["bands"].as_u64().unwrap_or(1).clamp(1, 64) as usize,
            rest: v["rest"].as_f64().unwrap_or(0.).clamp(0., 10.),
            threads: v["threads"].as_u64().unwrap_or(0) as usize,
            priority: v["priority"].as_str().unwrap_or("normal").to_owned(),
            reserve: v["reserve_mb"].as_u64().unwrap_or(0),
            pause: v["pause"].as_str().map(PathBuf::from),
        }
    }

    /// Call once, before any threads start.
    pub fn apply(&self) {
        if self.threads > 0 {
            rayon::ThreadPoolBuilder::new()
                .num_threads(self.threads)
                .build_global()
                .expect("thread pool");
        }
        let gpu = system::yield_to_others(&self.priority);
        println!(
            "Workload: {} bands, rest {:.0}%, {} priority{gpu}",
            self.bands,
            self.rest * 100.,
            self.priority
        );
    }

    /// Sleep in proportion to the work just finished. Returns the seconds spent.
    pub fn breathe(&self, busy: Duration) -> f64 {
        let nap = busy.mul_f64(self.rest);
        if nap > Duration::ZERO {
            std::thread::sleep(nap);
        }
        nap.as_secs_f64()
    }

    /// Between frames, hold while paused. Short of memory, hold for at most a minute, then carry on.
    pub fn wait_for_room(&self) {
        if self.pause.as_ref().is_some_and(|p| p.exists()) {
            println!("Paused. Run python studio.py unpause to continue.");
            while self.pause.as_ref().is_some_and(|p| p.exists()) {
                std::thread::sleep(Duration::from_millis(500));
            }
            println!("Continuing.");
        }
        let since = Instant::now();
        while self.reserve > 0 && system::free_megabytes().is_some_and(|m| m < self.reserve) {
            if since.elapsed().as_secs() >= 60 {
                println!("Memory is still short. Continuing slowly.");
                break;
            }
            std::thread::sleep(Duration::from_secs(1));
        }
    }
}

pub fn cpu_seconds() -> Option<f64> {
    system::cpu_seconds()
}

#[cfg(windows)]
mod system {
    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn SetPriorityClass(process: isize, class: u32) -> i32;
        fn SetProcessInformation(process: isize, kind: i32, data: *const u32, size: u32) -> i32;
        fn GetProcessTimes(
            process: isize,
            a: *mut u64,
            b: *mut u64,
            kernel: *mut u64,
            user: *mut u64,
        ) -> i32;
        fn GlobalMemoryStatusEx(status: *mut Memory) -> i32;
    }
    #[link(name = "gdi32")]
    unsafe extern "system" {
        fn D3DKMTSetProcessSchedulingPriorityClass(process: isize, class: i32) -> i32;
    }
    #[repr(C)]
    #[derive(Default)]
    struct Memory {
        size: u32,
        load: u32,
        total: u64,
        free: u64,
        rest: [u64; 5],
    }
    const ME: isize = -1;

    /// Lower CPU and GPU scheduling priority, plus Windows efficiency mode at the lowest setting.
    pub fn yield_to_others(priority: &str) -> String {
        let (cpu, gpu) = match priority {
            "low" => (0x40, 0),
            "below" => (0x4000, 1),
            _ => return String::new(),
        };
        unsafe {
            let cpu_ok = SetPriorityClass(ME, cpu) != 0;
            let gpu_ok = D3DKMTSetProcessSchedulingPriorityClass(ME, gpu) == 0;
            let quiet =
                priority == "low" && SetProcessInformation(ME, 4, [1u32, 1, 1].as_ptr(), 12) != 0;
            format!(" (cpu {cpu_ok}, gpu {gpu_ok}, efficiency mode {quiet})")
        }
    }
    pub fn free_megabytes() -> Option<u64> {
        let mut m = Memory {
            size: std::mem::size_of::<Memory>() as u32,
            ..Default::default()
        };
        (unsafe { GlobalMemoryStatusEx(&mut m) } != 0).then_some(m.free >> 20)
    }
    pub fn cpu_seconds() -> Option<f64> {
        let (mut a, mut b, mut kernel, mut user) = (0, 0, 0, 0);
        (unsafe { GetProcessTimes(ME, &mut a, &mut b, &mut kernel, &mut user) } != 0)
            .then_some((kernel + user) as f64 / 1e7)
    }
}
#[cfg(not(windows))]
mod system {
    pub fn yield_to_others(_: &str) -> String {
        String::new()
    }
    pub fn free_megabytes() -> Option<u64> {
        None
    }
    pub fn cpu_seconds() -> Option<f64> {
        None
    }
}
