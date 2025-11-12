This repository provides the DMSc_BI package. The recommended way to create a reproducible environment is with conda using the provided `environment.yml`.


## Install Miniconda

If you do not have **Conda** installed, it is recommended to install **Miniconda** first.

### Windows (WSL) / Linux

1. Download the latest Miniconda installer:
   ```bash
   wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh

## Create the conda environment

1. Create the environment from the environment.yml file:

```
conda env create -f environment.yml
```

2. Activate the environment:

```
conda activate dmsc_bi
```

## Install the package

Install from a conda channel :

```
conda install -c worawat300 dmsc_bi_tools
```


## Troubleshooting

- If conda environment creation fails, try updating conda and rerunning:

```
conda update -n base -c defaults conda
```


## Contributing

Dr. Worawat Dangsagul, 
National Institue of Health, Department of Medical Sciences, Mnistry of Public Health, Thailand
e-mail: worawat.d@dmsc.mail.go.th
