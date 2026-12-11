#!/bin/bash
# Script di avvio rapido per il Gestionale Aziendale

echo "=== Avvio WorkFlowPro - Gestionale Aziendale ==="

# Verifica se il venv esiste già, altrimenti lo crea
if [ ! -d "venv" ]; then
    echo "Creazione ambiente virtuale Python..."
    python3 -m venv venv
fi

# Attiva il venv
source venv/bin/activate

# Installa/aggiorna le dipendenze
pip install -r requirements.txt --quiet

# Avvia l'applicazione Flask
python app.py
