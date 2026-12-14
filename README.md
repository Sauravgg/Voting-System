# Voting System

A local desktop voting-system demonstration built with **Python, Tkinter, and SQLite**.

## Features

- Voter registration and sign-in.
- Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes, not plain text.
- Candidate list is stored in SQLite.
- Votes persist between application restarts.
- A database uniqueness constraint allows only one vote per registered account.
- Results are calculated from stored vote records.

## Requirements

- Python 3.9 or later
- Tkinter (included with most standard Python installations)

No third-party Python packages are required.

## Run

```bash
python "VOTING SYSTEM.py"
```

The first run creates `voting.db` in the project directory. The database is local to the machine running the app.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Important security limitation

This is an educational, single-machine demonstration—not an election platform. Local database files can be modified by a person with access to the computer; there is no independent voter verification, cryptographic ballot secrecy, audit trail, distributed consensus, or protection against a privileged administrator. Do not use it for real elections or collect real voter credentials. For a real deployment, authentication, authorization, ballot secrecy, auditing, threat modelling, and independent security review are mandatory.
