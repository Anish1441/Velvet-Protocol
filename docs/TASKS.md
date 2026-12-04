# Velvet Protocol — Development Workflow

This guide covers the standard Git workflow for working on **Velvet Protocol**.

---

## Developer Golden Rules

1. **NEVER push directly to `main`**. Every task must be done on its own feature branch.
2. **Keep branches focused**. Finish one scope of work, verify it locally, push the branch, and open a Pull Request.
3. **Always pull the latest `main`** before creating a new branch.

---

## Standard Workflow

### Step 1: Sync with `main`
```bash
git checkout main
git pull origin main
```

### Step 2: Create a feature branch
```bash
git checkout -b feature/<short-description>
```

### Step 3: Run your local environment
- **Backend (`server/`):**
  ```bash
  cd server
  pip install -r requirements.txt
  uvicorn main:app --reload --port 8000
  ```
- **Frontend (`client/`):**
  ```bash
  cd client
  npm install
  npm run dev
  ```

### Step 4: Commit and push
```bash
git add .
git commit -m "feat(<scope>): <short description>"
git push -u origin feature/<short-description>
```

### Step 5: Open a Pull Request on GitHub
Go to `https://github.com/Anish1441/Velvet-Protocol` and click **Compare & pull request**.

For shared API JSON schemas and environment setup, see [COLLABORATION.md](../COLLABORATION.md).
