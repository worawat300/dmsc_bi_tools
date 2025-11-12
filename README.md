# DMSc_BI Package Installation Guide

This guide details the steps to set up a reproducible environment and install the DMSc_BI package using Conda.

## 1. Install Miniconda

If you do not have **Conda** installed, it is highly recommended to install the lightweight distribution, **Miniconda**, first.

### 💻 macOS and 🐧 Windows (WSL) / Linux Installation (Command Line)

1.  **Determine your architecture and download the installer:**
    * **Linux / Windows (WSL) (x86_64):**
      ```bash
      wget [https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh](https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh)
      ```
    * **macOS (Intel x86_64):**
      ```bash
      curl -O [https://repo.anaconda.com/miniconda/Miniconda3-latest-MacOSX-x86_64.sh](https://repo.anaconda.com/miniconda/Miniconda3-latest-MacOSX-x86_64.sh)
      ```
    * **macOS (Apple Silicon/M1/M2/M3 arm64):**
      ```bash
      curl -O [https://repo.anaconda.com/miniconda/Miniconda3-latest-MacOSX-arm64.sh](https://repo.anaconda.com/miniconda/Miniconda3-latest-MacOSX-arm64.sh)
      ```

2.  **Run the installer script:**
    * **Note:** Replace `<INSTALLER_FILE>` with the specific file name downloaded above (e.g., `Miniconda3-latest-MacOSX-arm64.sh`).
    ```bash
    bash <INSTALLER_FILE>
    ```
    * Follow the prompts: Review the license agreement, type `yes` to accept the terms, and press `ENTER` to confirm the installation location (or specify a new one).
    * When asked if you wish to run `conda init`, type `yes` to automatically initialize Conda in your shell.

3.  **Activate Changes:**
    * Close and re-open your terminal window (or run `source ~/.bashrc` or `source ~/.zshrc`) for the changes to take effect. The prompt should now show `(base)`.

---

## 2. Create and Activate the Conda Environment

The recommended way to create a reproducible environment is with conda using the provided `environment.yml`.

1.  **Download the `environment.yml` file:**
    * The `environment.yml` file can be viewed at:
      `https://github.com/worawat300/dmsc_bi_tools/blob/main/environment.yml`
    * You can download the file directly from the GitHub repository using the following command:
      ```bash
      wget [https://raw.githubusercontent.com/worawat300/dmsc_bi_tools/main/environment.yml](https://raw.githubusercontent.com/worawat300/dmsc_bi_tools/main/environment.yml)
      ```
    * *Note:* The `wget` command uses the "raw" GitHub link to ensure the file's content is downloaded correctly for Conda's use. (If you are on macOS and don't have `wget`, you can substitute `curl -O` for `wget`).

2.  **Create the environment from the file:**
    ```bash
    conda env create -f environment.yml
    ```

3.  **Activate the environment:**
    ```bash
    conda activate dmsc_bi
    ```
    * Your command line prompt should change to include `(dmsc_bi)`, confirming the environment is active.

---

## 3. Install the Package

Once the environment is active, install the package from the specified Conda channel.

* **Install from a conda channel:**
    ```bash
    conda install -c worawat300 dmsc_bi_tools
    ```

---

## 💡 Troubleshooting

* If Conda environment creation fails, try updating Conda and rerunning the creation command:
    ```bash
    conda update -n base -c defaults conda
    ```

---

## 👥 Contributing

* **Dr. Worawat Dangsagul**
* National Institue of Health, Department of Medical Sciences, Mnistry of Public Health, Thailand
* e-mail: worawat.d@dmsc.mail.go.th
