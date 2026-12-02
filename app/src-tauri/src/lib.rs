//! The Context Studio desktop shell.
//!
//! It starts the local server from the payload (see `payload.rs`), waits for its ready line
//! and a healthy `/api/v1/admin/health`, then navigates its window to the server's own
//! address, so the UI and the API are the same origin. While that happens the window shows
//! the bundled splash page; when the server will not start, or stops later, it shows that
//! page again with the reason, the log folder and a Restart button. Nothing restarts the
//! server by itself.
//!
//! Quitting closes the server's stdin (it exits gracefully) and kills it after 10 seconds.
//! A second launch focuses the running window (single instance); a launch after a crash
//! first stops a server the dead shell left behind (`server::stop_leftover`).
//!
//! Start-up timings go to `startup-timings.log` in the log folder.

mod health;
mod identity;
mod payload;
mod ready;
mod server;

use std::fs::{self, File, OpenOptions};
use std::io::{BufRead, BufReader, Write};
use std::process::{Child, ChildStdout};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Mutex, MutexGuard, PoisonError};
use std::thread;
use std::time::Instant;

use tauri::webview::PageLoadEvent;
use tauri::{AppHandle, Manager, RunEvent, Url};

use health::{wait_until_healthy, HealthFailure, HEALTH_PATH, HEALTH_TIMEOUT};
use payload::Payload;
use server::{Folders, StopOutcome, STOP_GRACE};

/// What the shell runs and where it keeps its files, fixed at launch.
struct Launch {
    payload: Result<Payload, String>,
    folders: Folders,
}

/// The running server. `generation` changes whenever the server is stopped or started, so a
/// watcher of an earlier server knows to stay quiet.
struct Supervisor {
    child: Mutex<Option<Child>>,
    generation: AtomicU64,
}

impl Supervisor {
    fn child(&self) -> MutexGuard<'_, Option<Child>> {
        self.child.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn is_current(&self, generation: u64) -> bool {
        self.generation.load(Ordering::SeqCst) == generation
    }

    /// True when there is no server process any more.
    fn server_gone(&self) -> bool {
        match self.child().as_mut() {
            None => true,
            Some(child) => child
                .try_wait()
                .map(|status| status.is_some())
                .unwrap_or(false),
        }
    }
}

/// The bundled splash page's address, to come back to when something goes wrong.
struct SplashUrl(Url);

struct Timings {
    started: Instant,
    file: Mutex<Option<File>>,
}

impl Timings {
    fn record(&self, phase: &str) {
        let line = format!("{phase} {:.3}\n", self.started.elapsed().as_secs_f64());
        if let Some(file) = self
            .file
            .lock()
            .unwrap_or_else(PoisonError::into_inner)
            .as_mut()
        {
            let _ = file.write_all(line.as_bytes());
        }
    }
}

fn record(app: &AppHandle, phase: &str) {
    app.state::<Timings>().record(phase);
}

/// Start (or restart) the server for the window.
fn start_server(app: &AppHandle) {
    let launch = app.state::<Launch>();
    let supervisor = app.state::<Supervisor>();
    let generation = supervisor.generation.fetch_add(1, Ordering::SeqCst) + 1;

    let payload = match &launch.payload {
        Ok(payload) => payload,
        Err(message) => return show_error(app, message),
    };
    if server::stop_leftover(&launch.folders.data_dir, STOP_GRACE) {
        record(app, "leftover-server-stopped");
    }
    let mut child = match server::spawn(payload, &launch.folders) {
        Ok(child) => child,
        Err(error) => {
            return show_error(app, &format!("The server could not be started: {error}."))
        }
    };
    record(app, "server-spawned");
    let stdout = child.stdout.take().expect("stdout is piped");
    *supervisor.child() = Some(child);
    watch_server(app.clone(), stdout, generation);
}

/// Follow the server from start-up on: show the UI once it is healthy, the error page if it fails.
fn watch_server(app: AppHandle, stdout: ChildStdout, generation: u64) {
    thread::spawn(move || {
        let supervisor = app.state::<Supervisor>();
        let mut lines = BufReader::new(stdout).lines();

        let Some(port) = ready::read_ready_port(&mut lines) else {
            if supervisor.is_current(generation) {
                record(&app, "server-exited-before-ready");
                show_error(&app, "The server stopped while starting.");
            }
            return;
        };
        record(&app, "ready-line");

        let gone = || !supervisor.is_current(generation) || supervisor.server_gone();
        match wait_until_healthy(port, HEALTH_PATH, HEALTH_TIMEOUT, gone) {
            Ok(()) => {
                record(&app, "healthy");
                navigate(&app, &format!("http://127.0.0.1:{port}/"));
            }
            Err(failure) => {
                if supervisor.is_current(generation) {
                    let (phase, message) = match failure {
                        HealthFailure::TimedOut => {
                            ("health-timeout", "The server did not become healthy.")
                        }
                        HealthFailure::ServerGone => (
                            "server-exited-before-healthy",
                            "The server stopped while starting.",
                        ),
                    };
                    record(&app, phase);
                    show_error(&app, message);
                }
                return;
            }
        }

        // The server's stdout closes when it exits; if nobody asked it to, say so.
        ready::drain(lines);
        if supervisor.is_current(generation) {
            record(&app, "server-exited");
            show_error(&app, "The server stopped unexpectedly.");
        }
    });
}

/// Stop the server (stdin closed, killed after the grace period) and silence its watcher.
fn stop_server(app: &AppHandle) {
    // Nothing is managed when set-up failed before it got this far
    let (Some(supervisor), Some(launch)) =
        (app.try_state::<Supervisor>(), app.try_state::<Launch>())
    else {
        return;
    };
    supervisor.generation.fetch_add(1, Ordering::SeqCst);
    let Some(mut child) = supervisor.child().take() else {
        return;
    };
    let outcome = server::stop(&mut child, &launch.folders.data_dir, STOP_GRACE);
    record(
        app,
        if outcome == StopOutcome::Killed {
            "server-killed"
        } else {
            "server-stopped"
        },
    );
}

fn navigate(app: &AppHandle, url: &str) {
    let result = Url::parse(url)
        .map_err(|error| error.to_string())
        .and_then(|url| {
            let window = app.get_webview_window("main").ok_or("no window")?;
            window.navigate(url).map_err(|error| error.to_string())
        });
    if let Err(error) = result {
        eprintln!("could not open {url}: {error}");
    }
}

/// Show the splash page's error state: the reason, the log folder and a Restart button.
fn show_error(app: &AppHandle, message: &str) {
    let mut url = app.state::<SplashUrl>().0.clone();
    let log_dir = app.state::<Launch>().folders.log_dir.display().to_string();
    url.query_pairs_mut()
        .append_pair("error", message)
        .append_pair("log", &log_dir);
    navigate(app, url.as_str());
}

/// The splash page's Restart button.
#[tauri::command]
fn restart_server(app: AppHandle) {
    thread::spawn(move || {
        stop_server(&app);
        navigate(&app, app.state::<SplashUrl>().0.as_str());
        start_server(&app);
    });
}

fn focus_window(app: &AppHandle) {
    if let Some(window) = app.get_webview_window("main") {
        let _ = window.unminimize();
        let _ = window.show();
        let _ = window.set_focus();
    }
}

/// The configuration built into this binary (the identifier is in it).
fn context() -> tauri::Context<tauri::Wry> {
    tauri::generate_context!()
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let started = Instant::now();
    let app = tauri::Builder::default()
        // First, so a second launch exits before it sets anything up
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            focus_window(app)
        }))
        .invoke_handler(tauri::generate_handler![restart_server])
        .on_page_load(|webview, payload| {
            if payload.event() == PageLoadEvent::Finished {
                let phase = if payload.url().scheme() == "http" {
                    "ui-loaded"
                } else {
                    "splash-loaded"
                };
                record(webview.app_handle(), phase);
            }
        })
        .setup(move |app| {
            let folders = Folders {
                data_dir: app.path().app_data_dir()?,
                log_dir: app.path().app_log_dir()?,
            };
            // Before anything is written: a dev run must not touch the release app's folders
            identity::check(
                &app.config().identifier,
                cfg!(debug_assertions),
                &[&folders.data_dir, &folders.log_dir],
            )?;
            if let Ok(executable) = std::env::current_exe() {
                identity::check_bundle(&executable, &app.config().identifier)?;
            }
            fs::create_dir_all(&folders.data_dir)?;
            fs::create_dir_all(&folders.log_dir)?;
            let timings_file = OpenOptions::new()
                .create(true)
                .append(true)
                .open(folders.log_dir.join("startup-timings.log"))
                .ok();
            app.manage(Timings {
                started,
                file: Mutex::new(timings_file),
            });
            record(app.handle(), "setup");

            let payload = payload::locate(
                &app.path().resource_dir()?,
                payload::checkout_root().as_deref(),
            );
            app.manage(Launch { payload, folders });
            app.manage(Supervisor {
                child: Mutex::new(None),
                generation: AtomicU64::new(0),
            });
            let window = app
                .get_webview_window("main")
                .ok_or("the main window is missing")?;
            app.manage(SplashUrl(window.url()?));

            // Off the setup thread: stopping a leftover server can take a while
            let handle = app.handle().clone();
            thread::spawn(move || start_server(&handle));
            Ok(())
        })
        .build(context())
        .expect("error while building tauri application");

    app.run(|app, event| {
        if let RunEvent::Exit = event {
            stop_server(app);
        }
    });
}
