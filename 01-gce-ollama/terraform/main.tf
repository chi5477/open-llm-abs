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
}
