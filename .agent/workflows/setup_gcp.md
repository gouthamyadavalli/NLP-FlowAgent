---
description: Set up Google Cloud Platform (GCP) environment for development
---

# Google Cloud Platform Setup Workflow

Follow these steps to configure your local environment for Google Cloud development.

1.  **Install Google Cloud SDK**
    If you haven't installed the `gcloud` CLI yet, follow the [official installation guide](https://cloud.google.com/sdk/docs/install).

2.  **Initialize gcloud**
    Run the initialization command to set up your configuration and login.
    ```bash
    gcloud init
    ```
    - Follow the prompts to log in with your Google account.
    - Select your project (`flowagent-479123`).
    - Select a default compute region (e.g., `us-central1`).

3.  **Set up Application Default Credentials (ADC)**
    This is critical for Python scripts to authenticate automatically.
    ```bash
    gcloud auth application-default login
    ```
    - A browser window will open. Sign in and allow access.

4.  **Verify Authentication**
    Check that your credentials are set up correctly.
    ```bash
    gcloud auth list
    ```
    You should see your account marked with an asterisk (*).

5.  **Enable Required APIs**
    Ensure the necessary APIs are enabled for your project.
    ```bash
    gcloud services enable aiplatform.googleapis.com storage.googleapis.com
    ```
