
## How to use

1. **Save the script** as `prepare_for_deepseek.py` in your project root.
2. **Install `pathspec`** (optional, for `.gitignore` support):  
   ```bash
   pip install pathspec
   ```
3. **Run:**  
   ```bash
   python prepare_for_deepseek.py
   ```

If you don’t have `pathspec`, the script will warn but continue – `.gitignore` rules simply won’t be applied, and the manual skip lists still work.

The duplicate‑file naming now uses the **full relative path** so that `app.js` from different directories gets names like `assets--js--app.js` and `public--assets--js--app.js` – no more accidental overwrites.
