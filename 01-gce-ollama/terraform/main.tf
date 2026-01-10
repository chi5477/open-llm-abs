resource "google_compute_instance" "llm_cpu" {
  name         = "llm-cpu"
  machine_type = "e2-standard-8"
  zone         = var.zone

  boot_disk {
    initialize_params {
      image = "projects/ubuntu-os-cloud/global/images/family/ubuntu-2204-lts"
      size  = 100
      type  = "pd-standard"
    }
  }

  network_interface {
    network = "default"
    access_config {}
  }

  tags = ["llm-internal"]

  scheduling {
    automatic_restart   = true
  }

  lifecycle {
    ignore_changes = [metadata["ssh-keys"]]
  }
}

resource "google_compute_firewall" "allow_ollama_11434" {
  name    = "allow-ollama-11434"
  network = "default"

  allow {
    protocol = "tcp"
    ports    = ["11434"]
  }

  source_ranges = ["0.0.0.0/0"]
  target_tags   = ["llm-internal"]
}
