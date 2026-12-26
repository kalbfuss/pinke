# pinke

Project cost estimation software.

A cross-platform desktop and mobile application built with Python and Kivy.
Create projects, enter line items (quantity × unit price), and see the
computed project total. Data is stored in a local SQLite database.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
```

For development with tests:

```bash
.venv/bin/pip install -e .[test]
```

## Run

```bash
.venv/bin/pinke
# or
.venv/bin/python -m pinke
```

## Test

```bash
.venv/bin/python -m pytest
```
