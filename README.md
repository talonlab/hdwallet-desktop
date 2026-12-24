<h1 align="center" style="border-bottom: none">
    <img height="100" alt="HDWallet" src="data/full-logo.svg">
</h1>

<p align="center">
    <a href="https://github.com/talonlab/hdwallet-desktop/releases" target="_blank">Releases</a> · <a href="https://talonlab.gitbook.io/hdwallet/manual" target="_blank">Manual</a> ·  <a href="#donations">Donation</a>
</p>

<div align="center">

![GitHub Created At](https://img.shields.io/github/created-at/talonlab/hdwallet-desktop)
![GitHub License](https://img.shields.io/github/license/talonlab/hdwallet-desktop?style=flat&color=black)
![Platforms](https://img.shields.io/badge/platforms-Windows%20%7C%20Linux-blue)
![GitHub Release](https://img.shields.io/github/v/release/talonlab/hdwallet-desktop)
![GitHub Release Date](https://img.shields.io/github/release-date/talonlab/hdwallet-desktop)
![Downloads](https://img.shields.io/github/downloads/talonlab/hdwallet-desktop/total)


</div>

A cross-platform client desktop application built on the [Hierarchical Deterministic (HD) Wallet Library](https://github.com/talonlab/python-hdwallet). This application leverages the Python-based library for the implementation of a hierarchical deterministic wallet generator for more than 200 multiple cryptocurrencies. 

![Desktop Application](data/hdwallet.gif)


## Installation

### For Windows (64-bit)

To install on Windows, download one of the following from the Releases page:

- MSI Installer– Recommended for a guided installation process.

- Executable (.exe) – A standalone version that runs without installation.

Once downloaded, double-click the .msi or .exe file and follow the on-screen instructions to complete the installation.

### For Linux

To install on Linux, download one of the following from the Releases page:

Note: For ubuntu >= 22.04 install required libraries

```
sudo apt-get update
sudo apt-get install libxcb-cursor0 libxcb-cursor-dev
```


- Debian Package (.deb) – Recommended for Debian-based systems like Ubuntu and Debian.

    Installation: Open a terminal, navigate to the download location, and run:
    ```
    sudo dpkg -i hdwallet-desktop-x.x.x-amd64.deb
    ```

- AppImage– A portable format compatible with most Linux distributions.

    Installation: Make the file executable and run:
    ```
    chmod +x hdwallet-desktop-x.x.x-x86_64.AppImage
    ```
    ```
    ./hdwallet-desktop-x.x.x-x86_64.AppImage
    ```


## Development

Fork the Repository: Fork this repository to your GitHub account.

Clone Locally: Clone the repository to your local machine. You can also clone the latest development version directly from GitHub:

```
git clone https://github.com/talonlab/hdwallet-desktop.git
```

Install Requirements: Navigate to the project directory and install the required dependencies:

```
pip install -r requirements.txt
```

Python 3.10 to 3.15 is supported. On Python 3.10 to 3.13 the fast `coincurve` backend is installed from a prebuilt wheel. On Python 3.14 and newer `coincurve` has no prebuilt wheel, so it is not installed and the HDWallet library uses its pure-Python `ecdsa` backend instead: the results are identical, only secp256k1 derivation is slower.

Run the Application: Start the app from the project directory:

```
python launch.py
```

Build the Packages: Each package is built on its own platform and written to the `dist` directory. For self-contained release packages, build with Python 3.10, 3.11 or 3.12.

```
# Linux .rpm (needs rpmbuild: "rpm-build" on Fedora, "rpm" on Debian/Ubuntu)
python build_rpm.py

# Linux .AppImage and .deb (needs dpkg-deb: "dpkg" on Fedora)
python build_deb.py

# Windows .msi (run on Windows)
python setup.py bdist_msi
```


## Contributing

Feel free to open an [issue](https://github.com/talonlab/hdwallet-desktop/issues) if you find a problem,
or a pull request if you've solved an issue. And also any help in testing, development,
documentation and other tasks is highly appreciated and useful to the project.
There are tasks for contributors of all experience levels.


## Donations

If you find this application valuable, you can support by donating to one of the addresses below.

<table>
  <tr>
    <td rowspan="3" align="center"><img src="https://raw.githubusercontent.com/meherett/meherett.github.io/refs/heads/master/public/png/donations/bitcoin.png" alt="Bitcoin donation QR code" width="110"></td>
    <th align="left" width="420">Bitcoin & Bitcoin Cash</th>
  </tr>
  <tr>
    <td>1ERyccKLgR58BCgCBjB9Gc7SFCuCpNF2jd</td>
  </tr>
  <tr>
    <td>BTC & BCH</td>
  </tr>
</table>

<table>
  <tr>
    <td rowspan="3" align="center"><img src="https://raw.githubusercontent.com/meherett/meherett.github.io/refs/heads/master/public/png/donations/evm.png" alt="EVM-Chains donation QR code" width="110"></td>
    <th align="left" width="420">Ethereum, BNB Chain, Polygon, ...</th>
  </tr>
  <tr>
    <td>0x95588Af254B66f766Ce79fCC2F3aA92A77C89f1c</td>
  </tr>
  <tr>
    <td>ETH, BNB, POL, USDT, USDC, ...</td>
  </tr>
</table>

## License

Distributed under the [MIT](https://github.com/talonlab/hdwallet-desktop/blob/master/LICENSE) license. See ``LICENSE`` for more information.

## Terms and Conditions

By using this project, you agree to the [Terms and Conditions](https://talonlab.gitbook.io/hdwallet/terms-and-conditions).

## Privacy Policy

To understand how your data is used, please review our [Privacy Policy](https://talonlab.gitbook.io/hdwallet/privacy-policy).
