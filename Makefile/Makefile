# Name of your virtual environment folder
VENV_NAME = venv

# Python executable
PYTHON = python

# ---------------- Commands ----------------

# Setup virtual environment and install requirements
setup:
	$(PYTHON) -m venv $(VENV_NAME)
	$(VENV_NAME)/Scripts/pip install --upgrade pip
	$(VENV_NAME)/Scripts/pip install -r requirements.txt
	@echo "✅ Virtual environment created and requirements installed."

# Run GUI app
gui:
	$(VENV_NAME)/Scripts/python app.py
	