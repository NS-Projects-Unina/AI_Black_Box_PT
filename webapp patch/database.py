import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_PATH = os.environ.get(
    'DB_PATH',
    os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gestionale.db')
)

def get_db_connection():
    """Restituisce una connessione al database SQLite con row_factory Row per accesso dizionario."""
    db_dir = os.path.dirname(os.path.abspath(DB_PATH))
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    """Inizializza le tabelle del database e inserisce i dati di esempio iniziali se non presenti."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Tabella Utenti
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS utenti (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            ruolo TEXT NOT NULL CHECK(ruolo IN ('Amministratore', 'Dipendente')),
            nome_completo TEXT NOT NULL,
            email TEXT NOT NULL,
            telefono TEXT,
            dipartimento TEXT,
            data_creazione TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Tabella Note Spese
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS note_spese (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            utente_id INTEGER NOT NULL,
            titolo TEXT NOT NULL,
            categoria TEXT NOT NULL,
            importo REAL NOT NULL,
            data_spesa DATE NOT NULL,
            descrizione_attivita TEXT NOT NULL,
            stato TEXT NOT NULL DEFAULT 'In attesa' CHECK(stato IN ('In attesa', 'Approvata', 'Rifiutata')),
            data_inserimento TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (utente_id) REFERENCES utenti(id) ON DELETE CASCADE
        )
    ''')

    # Se non ci sono utenti, inseriamo i profili di test predefiniti
    cursor.execute('SELECT COUNT(*) as count FROM utenti')
    if cursor.fetchone()['count'] == 0:
        utenti_iniziali = [
            (
                'admin',
                generate_password_hash('Admin123!'),
                'Amministratore',
                'Mario Rossi',
                'mario.rossi@azienda.local',
                '+39 02 1234567',
                'Direzione Generale'
            ),
            (
                'luca.bianchi',
                generate_password_hash('Dipendente123!'),
                'Dipendente',
                'Luca Bianchi',
                'luca.bianchi@azienda.local',
                '+39 02 9876543',
                'Sviluppo Software'
            ),
            (
                'giulia.verdi',
                generate_password_hash('Dipendente123!'),
                'Dipendente',
                'Giulia Verdi',
                'giulia.verdi@azienda.local',
                '+39 02 5554321',
                'Consulenza & Vendite'
            ),
            (
                'marco.neri',
                generate_password_hash('Dipendente123!'),
                'Dipendente',
                'Marco Neri',
                'marco.neri@azienda.local',
                '+39 02 4443322',
                'Assistenza Clienti'
            )
        ]

        cursor.executemany('''
            INSERT INTO utenti (username, password_hash, ruolo, nome_completo, email, telefono, dipartimento)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', utenti_iniziali)

        # Inseriamo alcune note spese di test per i dipendenti
        note_spese_iniziali = [
            (
                2, # Luca Bianchi
                'Viaggio meeting cliente Milano',
                'Trasporto',
                45.50,
                '2026-11-10',
                'Biglietto treno A/R per incontro tecnico con il cliente per definizione requisiti architetturali.',
                'Approvata'
            ),
            (
                2, # Luca Bianchi
                'Pranzo di lavoro con stakeholder',
                'Vitto',
                32.00,
                '2026-11-10',
                'Pranzo di lavoro a conclusione del meeting tecnico sul nuovo modulo software.',
                'Approvata'
            ),
            (
                3, # Giulia Verdi
                'Pernottamento trasferta Roma',
                'Alloggio',
                120.00,
                '2026-11-12',
                'Pernottamento hotel per partecipazione alla conferenza nazionale sulla sicurezza informatica.',
                'In attesa'
            ),
            (
                3, # Giulia Verdi
                'Acquisto materiale promozionale',
                'Materiale',
                68.40,
                '2026-11-14',
                'Acquisto brochure e cancelleria per lo stand aziendale durante l’evento.',
                'In attesa'
            ),
            (
                4, # Marco Neri
                'Rinnovo certificazione professionale',
                'Formazione',
                180.00,
                '2026-11-05',
                'Esame di certificazione ITIL Foundation per aggiornamento competenze di supporto.',
                'Approvata'
            )
        ]

        cursor.executemany('''
            INSERT INTO note_spese (utente_id, titolo, categoria, importo, data_spesa, descrizione_attivita, stato)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', note_spese_iniziali)

    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print("Database inizializzato con successo!")
