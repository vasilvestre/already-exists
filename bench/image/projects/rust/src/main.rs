//! relay: sends jobs to an agent on another machine and prints its answers.
use serde::{Deserialize, Serialize};
use std::io::{BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};

#[derive(Serialize, Deserialize)]
struct Job {
    id: u32,
    command: String,
}

const ADDR: &str = "127.0.0.1:7000";

fn agent() -> std::io::Result<()> {
    for stream in TcpListener::bind(ADDR)?.incoming() {
        let mut stream = stream?;
        let mut line = String::new();
        BufReader::new(stream.try_clone()?).read_line(&mut line)?;
        let job: Job = serde_json::from_str(&line)?;
        writeln!(stream, "job {} received: {}", job.id, job.command)?;
    }
    Ok(())
}

fn send(command: String) -> std::io::Result<()> {
    let mut stream = TcpStream::connect(ADDR)?;
    writeln!(stream, "{}", serde_json::to_string(&Job { id: 1, command })?)?;
    let mut answer = String::new();
    BufReader::new(stream).read_line(&mut answer)?;
    print!("{answer}");
    Ok(())
}

fn main() -> std::io::Result<()> {
    match std::env::args().nth(1) {
        Some(a) if a == "agent" => agent(),
        Some(command) => send(command),
        None => Ok(eprintln!("usage: relay agent | relay COMMAND")),
    }
}
