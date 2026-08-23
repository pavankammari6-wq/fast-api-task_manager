# FastAPI Project (VS Code Ready)

This project contains pre-configured Visual Studio Code debugger launch configs, environment settings, and an API test file.

## 🚀 Quick Setup in Visual Studio Code

1. **Extract & Open in VS Code:**
   - Unzip this folder.
   - Open VS Code -> `File` -> `Open Folder...` -> Select `fastapi_vscode_project`.

2. **Open Integrated Terminal (`Ctrl + \`` or `Cmd + \``):**
   ```bash
   # Create virtual environment
   python -m venv .venv

   # Activate environment:
   # On macOS/Linux:
   source .venv/bin/activate
   # On Windows (PowerShell/CMD):
   .venv\Scripts\activate

   # Install dependencies
   pip install -r requirements.txt
   ```

3. **Run or Debug directly in VS Code:**
   - Press **`F5`** (or go to *Run and Debug* tab) and select **`FastAPI: Run App`**.
   - Your API is live at `http://127.0.0.1:8000`.

4. **Interactive Docs & Testing:**
   - **Swagger Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
   - **REST Client:** Open `api_test.http` in VS Code and click **"Send Request"** above any endpoint.
