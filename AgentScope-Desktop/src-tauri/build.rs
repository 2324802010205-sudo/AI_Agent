#[path = "src/sidecar_digest.rs"]
mod sidecar_digest;

use std::{env, path::PathBuf};

fn main() {
    let target = env::var("TARGET").expect("Cargo target");
    let sidecar = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("binaries")
        .join(format!("agentscope-backend-{target}.exe"));
    println!("cargo:rerun-if-changed={}", sidecar.display());
    if sidecar.is_file() {
        let digest =
            sidecar_digest::file_sha256(&sidecar).expect("hash bundled AgentScope backend");
        println!("cargo:rustc-env=AGENTSCOPE_BUNDLED_BACKEND_SHA256={digest}");
    }
    tauri_build::build()
}
