# QKD Authentication Benchmark Framework

## Overview

This project implements and benchmarks different authentication mechanisms for Quantum Key Distribution (QKD) communication systems.

The framework simulates two QKD parties (Alice and Bob) communicating over an authenticated classical channel using localhost TCP sockets.

The project focuses on comparing:

- Post-Quantum Cryptography (PQC) based authentication
- Pre-Shared Key (PSK) based authentication
- Poly1305 Wegman-Carter MAC authentication
- HMAC-SHA256 authentication

The benchmark measures:

- Initial authentication time
- Subsequent authentication (MAC) time
- Total protocol execution time
- Statistical properties such as variance and standard deviation

---

# Features

- ML-DSA-65 authentication using liboqs
- PSK-based authentication
- Poly1305 MAC implementation
- HMAC-SHA256 implementation
- Nonce-based replay protection
- Two-way authentication between Alice and Bob
- Statistical analysis tools
- Histogram + KDE visualization using seaborn

---

# Installation

## 0. Clone the Repository

First clone the project repository from GitLab:

```bash
git clone https://gitlab.tue.nl/ths/2026-beps/qkd-authentication-software-implementation.git
```

Enter the project directory:

```bash
cd qkd-authentication-software-implementation
```

All required project files are included in this repository, including:

* `Alice.py`
* `Bob.py`
* `generate_key.py`
* `average.py`
* `data.py`
* `Benchmark.sh`
* `shared_key.bin`
* `time_logs_1.txt`
* `time_logs_2.txt`

---


## 1. Install System Dependencies

```bash
sudo apt update

sudo apt install -y \
    git \
    cmake \
    ninja-build \
    build-essential \
    python3 \
    python3-pip \
    python3-venv \
    libssl-dev
```

---

# 2. Create Python Virtual Environment

```bash
python3 -m venv venv
. venv/bin/activate
```


---

# 3. Install liboqs

Clone and build liboqs:

```bash
git clone --branch 0.15.0 https://github.com/open-quantum-safe/liboqs.git

cd liboqs

mkdir build
cd build

cmake -GNinja ..
ninja

sudo ninja install
```

Update linker cache:

```bash
sudo ldconfig
```

---

# 4. Install liboqs-python

Clone the Python wrapper:

```bash
cd ~

git clone https://github.com/open-quantum-safe/liboqs-python.git

cd liboqs-python
```

Install the wrapper:

```bash
pip install .
```

---

# 5. Install Python Dependencies

Create a `requirements.txt` file containing:

```text
cryptography
numpy
matplotlib
seaborn
pandas
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

# 6. Verify Installation

Run:

```bash
python3 -c "import oqs; print(oqs.oqs_version())"
```
---

# Generate Shared Key

Generate a pre-shared symmetric key:

```bash
python3 generate_key.py
```

This key is put inside the shared_key.bin file.

This key also serves as the final key obtained from an imaginary QKD protocol used for the subsequent MAC authentication rounds.



# Running the Authentication Protocol

Open two terminals.

## Terminal 1 (Bob)

```bash
python3 Bob.py
```

## Terminal 2 (Alice)

```bash
python3 Alice.py
```

Time results are stored in:

```text
time_logs_1.txt
```

---

# Benchmarking

To automatically execute multiple benchmark iterations:

```bash
chmod +x Benchmark.sh

./Benchmark.sh
```

To adjust the amount of iterations, open the Benchmark.sh file and change the last number of the for loop, in this case 500:
```bash
for i {1..500}; do
```

---

# Modes

To select a mode, open the Alice.py and Bob.py files and change the following commands:
```python
mode = "PSK" # PSK or PQC
mac_mode = "POLY" # POLY or HMAC
```

These commands can be found at around line 70-75.


## PQC Mode

Uses ML-DSA-65 digital signatures through liboqs.

This simulates a post-quantum secure initial authentication phase between two QKD parties.

*Technically every PQC algorithm from the [liboqs](https://github.com/open-quantum-safe/liboqs) library is supported, although not explicitly tested for this project.

---

## PSK Mode

Uses a pre-shared symmetric secret (`shared_key.bin`) for initial authentication.

This simulates trusted initial deployment scenarios.

---

## POLY Mode

Uses Poly1305 one-time MAC authentication.

Poly1305 is based on the Wegman-Carter authentication principle and is commonly used in high-speed authenticated encryption systems.

---

## HMAC Mode

Uses HMAC-SHA256 authentication.

Unlike Poly1305, HMAC does not require one-time keys and is widely used across the internet.

---

# Benchmark Output Format

Each benchmark result is stored as:

```text
INITIAL_AUTH_MODE,SUBSEQUENT_AUTH_MODE,SIGNING_TIME_MS,MAC_TIME_MS,TOTAL_TIME_MS
```

Example:

```text
PQC,POLY,1.221994,0.664371,2.387976
```

Meaning:

PQC was used as initial authentication and Poly1305 as subsequent authentication. Signing and verifying took 1.22 ms, creating and verifying MACs took 0.66 ms, and the end-to-end total time of the protocol took 2.39 ms.


---

# Statistical Analysis

The `average.py` script computes:

- Average
- Variance
- Standard deviation

for:
- signing/authentication time
- MAC time
- total protocol time

Addtionally, the total amount of runs for each mode combination is provided.

---

## Visualization

The project includes a visualization script called `data.py` for analyzing benchmark results stored in `time_logs_1.txt`. Furthermore, it has the ability to visualize an additional set of benchmark results stored in `time_logs_2.txt`, which can be obtained from a diffent system. This enables the user to compare results obtained from two separate devices.

The script generates:

- 4 separate subfigures.
- KDE (Kernel Density Estimation) curves.
- Mean indicators for each authentication mode combination, together with its standard deviation.

The following mode combinations are visualized separately:

- `PQC-POLY`
- `PQC-HMAC`
- `PSK-POLY`
- `PSK-HMAC`

### Running the Visualization

After benchmark data has been collected into `time_logs_1.txt` and `time_logs_2.txt`, run:

```bash
python3 data.py
```

If only one system is tested, the user can copy and paste their results from `time_logs_1.txt` into `time_logs_2.txt` to get the code working without any errors.

---

# Notes

- Benchmark timings may vary due to:
  - CPU scheduling
  - socket buffering
  - Python runtime overhead
  - operating system background processes

Warmup packets and synchronization messages are used to reduce measurement noise.

---

## License

[MIT](https://choosealicense.com/licenses/mit/)