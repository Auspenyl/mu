# Team Python Setup (No Machine-Specific Paths)

This project uses a workspace-local virtual environment (`venv`) so every teammate can use their own Python installation path.

## 1) Confirm Python is available

Windows PowerShell:

```powershell
py --version
```

or

```powershell
python --version
```

## 2) Create local virtual environment

Windows PowerShell:

```powershell
python -m venv venv
```

macOS/Linux:

```bash
python3 -m venv venv
```

## 3) Activate virtual environment

Windows PowerShell:

```powershell
venv\Scripts\activate
```

Windows CMD:

```cmd
venv\Scripts\activate.bat
```

macOS/Linux:

```bash
source venv/bin/activate
```

## VS Code Interpreter

After creating the environment, run `Python: Select Interpreter` and choose:

`./venv/Scripts/python.exe`

## 4) Install dependencies

```bash
pip install -r requirements.txt
```

## 5) Configure environment variables

Create `.env` from `.env.example`, then update at least:

- `SECRET_KEY`
- `DATABASE_URL`

Example MySQL URL format:

`mysql+pymysql://username:password@127.0.0.1:3306/smart_rental`

## 6) Run the project

```bash
python run.py
```

or use VS Code Run and Debug: `Flask: run.py`.

## Notes

- `.vscode/settings.json` is team-shared and uses `${workspaceFolder}/venv`.
- No absolute local Python path is committed.
- Each teammate only needs to create `venv` once in project root.
