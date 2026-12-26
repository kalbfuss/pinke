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

### Run inside the devcontainer

The devcontainer mounts the host's X server directly and exposes it as
display `:77` (see `.devcontainer/devcontainer.json` and
`.devcontainer/xauth-setup.sh`; the VS Code display relay on `:0` cannot
provide GLX). After creating or rebuilding the container
("Dev Containers: Rebuild Container"), the app starts as usual and the
window appears on the host desktop.

The host's X cookie rotates on every host login. After re-logging into the
host, restart the container or re-run `.devcontainer/xauth-setup.sh` to
pick up the new cookie.

If you work from a shell that inherited its environment from the Mistral
Vibe extension (e.g. an agent-spawned terminal), `LD_LIBRARY_PATH` points
to the extension's bundled `libstdc++`, which is too old for Mesa. This
breaks everything that loads native graphics libraries: the app exits with
"No matching FB config found", and the test suite aborts when it imports
Kivy. Prefix such commands with `env -u LD_LIBRARY_PATH`, e.g.
`env -u LD_LIBRARY_PATH .venv/bin/pinke` or
`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`.

## Test

```bash
.venv/bin/python -m pytest
```
