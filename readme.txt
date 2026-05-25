See readme.md for installation and usage instructions.


› how do i run it now


• Run it like this from /home/user/SalimTokenSaver:

  python3 -m venv llmenv
  source llmenv/bin/activate
  pip install -r requirements.txt

  Then compress text:

  python3 compress.py --text "Create a README file for this project." --show-stats

  Or compress a file:

  python3 compress.py --file prompt.txt --rate 0.7 --show-stats

  First run may take time because LLMLingua downloads its model.
  
