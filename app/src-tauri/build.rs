//! A debug build is a different app from the release build: it merges `dev-identity.conf.json`
//! (its own bundle identifier, so its app-data, log and cache folders and its single-instance
//! lock are separate). `src/identity.rs` fails the tests and the app's start if that does not
//! hold. A `TAURI_CONFIG` the caller already set (`tauri dev --config`) is kept.

use std::{env, fs};

const DEV_IDENTITY: &str = "dev-identity.conf.json";

fn main() {
    println!("cargo:rerun-if-changed={DEV_IDENTITY}");
    println!("cargo:rerun-if-env-changed=TAURI_CONFIG");
    if env::var("PROFILE").as_deref() == Ok("debug") && env::var_os("TAURI_CONFIG").is_none() {
        let overlay = fs::read_to_string(DEV_IDENTITY).expect("dev-identity.conf.json is missing");
        let overlay = serde_json::from_str::<serde_json::Value>(&overlay)
            .expect("dev-identity.conf.json is not JSON")
            .to_string();
        // For tauri-build below, and for the `generate_context!` macro when rustc compiles the crate
        env::set_var("TAURI_CONFIG", &overlay);
        println!("cargo:rustc-env=TAURI_CONFIG={overlay}");
    }
    tauri_build::build()
}
