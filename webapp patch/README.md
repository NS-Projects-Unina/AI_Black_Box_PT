# WorkFlowPro - Web App Gestionale Aziendale Interna

Un'applicazione web gestionale completa, intuitiva e sicura progettata per piccole aziende, sviluppata in **Python (Flask)** e **SQLite**, con interfaccia grafica moderna e responsiva basata su **Bootstrap 5**.

---

## 🌟 Funzionalità Principali

### 1. Sistema di Autenticazione e Controllo degli Accessi (RBAC)
- Supporto a due ruoli distinti: **Amministratore** e **Dipendente**.
- Password archiviate in modo sicuro tramite hashing crittografico (Scrypt / PBKDF2 via `werkzeug.security`).
- Protezione degli endpoint tramite decoratori personalizzati (`@login_required`, `@admin_required`).
- Gestione della sessione con cookie protetti (`HttpOnly`, `SameSite=Lax`).

### 2. Sezione "Gestione Dipendenti" (Riservata all'Amministratore)
- **Barra di ricerca integrata**: permette all'amministratore di cercare i dipendenti inserendo il nome, cognome, username o dipartimento.
- **Riepilogo aziendale**: tabella con contatti, dipartimento, numero di note spese sottomesse e importo totale richiesto.
- **Dettaglio Dipendente e Note Spese**: cliccando su un dipendente, l'amministratore visualizza tutte le sue note spese con:
  - Data della spesa e categoria;
  - **Descrizione testuale dettagliata delle attività svolte**;
  - Importo in Euro;
  - Stato di approvazione (`In attesa`, `Approvata`, `Rifiutata`);
  - Pulsanti rapidi per **approvare** o **rifiutare** ogni singola nota spese.

### 3. Sezione "Profilo / Note Spese" (Per Dipendenti ed Utenti)
- **Aggiornamento Dati Anagrafici**: ogni dipendente può visualizzare e aggiornare il proprio nome completo, email aziendale, recapito telefonico, dipartimento e facoltativamente la password.
- **Invio Nuova Nota Spese**: modulo per caricare una spesa sostenuta specificando:
  - Titolo della spesa;
  - Categoria (Trasporto, Vitto, Alloggio, Materiale & Forniture, Formazione, Altro);
  - Importo numerico con decimali;
  - Data della spesa;
  - **Descrizione testuale esaustiva dell'attività lavorativa svolta**.
- **Storico Note Spese**: elenco ordinato di tutte le proprie spese con badge di stato in tempo reale.

### 4. Dashboard Home
- Pagina centrale che collega tutte le funzionalità dell'applicazione.
- Badge identificativo del ruolo corrente (`Amministratore` in rosso, `Dipendente` in azzurro).
- Metriche e KPI immediati (note in attesa, totale rimborsi approvati, dipendenti totali).
- Tabella delle ultime attività registrate.

---

## 🔑 Credenziali Preconfigurate per i Test

All'avvio, il database viene automaticamente creato e popolato con utenti e note spese di esempio:

| Ruolo | Username | Password | Nome Completo | Dipartimento |
| :--- | :--- | :--- | :--- | :--- |
| **Amministratore** | `admin` | `Admin123!` | Mario Rossi | Direzione Generale |
| **Dipendente** | `luca.bianchi` | `Dipendente123!` | Luca Bianchi | Sviluppo Software |
| **Dipendente** | `giulia.verdi` | `Dipendente123!` | Giulia Verdi | Consulenza & Vendite |
| **Dipendente** | `marco.neri` | `Dipendente123!` | Marco Neri | Assistenza Clienti |

*(Nella schermata di login è presente anche un comodo pulsante "Usa" per compilare automaticamente i campi con queste credenziali durante le prove).*

---

## 🚀 Come Avviare l'Applicazione

### Metodo 1: Script Rapido (Consigliato)
Nel terminale, all'interno della cartella del progetto:
```bash
./run.sh
```

### Metodo 2: Comandi Manuali
1. Crea e attiva l'ambiente virtuale:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
2. Installa le dipendenze:
   ```bash
   pip install -r requirements.txt
   ```
3. Avvia il server:
   ```bash
   python app.py
   ```

Una volta avviato, apri il browser all'indirizzo:
👉 **`http://127.0.0.1:5000`**

---

## 🧪 Esecuzione dei Test di Verifica

Per verificare il corretto funzionamento di tutte le funzionalità e della logica di sicurezza:
```bash
./venv/bin/python3 -m unittest test_app.py
```

---

## 🛡️ Best Practice di Sicurezza Implementate
- **Prevenzione SQL Injection**: Tutte le query al database SQLite utilizzano parametri di binding preparati (`?`), impedendo qualsiasi iniezione di codice malevolo tramite la barra di ricerca o i form.
- **Prevenzione Cross-Site Scripting (XSS)**: Il motore di template Jinja2 esegue automaticamente l'escape dell'output nei campi generati dagli utenti.
- **Controllo degli Accessi Basato sui Ruoli (RBAC)**: Verifica sia a livello di visualizzazione template che a livello di middleware/decoratori Python prima di elaborare qualsiasi richiesta.
- **Sicurezza delle Password**: Nessuna password in chiaro; generazione di hash crittografici moderni.
- **Validazione Dati**: Validazione lato server su tutti i tipi di input (importi positivi, campi obbligatori, controlli di stato ammessi).

---

## 📁 Struttura del Progetto

```text
webapp/
├── app.py                     # Applicazione Flask principale e controller delle rotte
├── database.py                # Schema SQLite, connessione e seed dati di test
├── requirements.txt           # Dipendenze Python (Flask, Werkzeug)
├── run.sh                     # Script di avvio rapido con un comando
├── test_app.py                # Test unitari e di sicurezza
├── gestionale.db              # Database SQLite (generato automaticamente all'avvio)
├── static/
│   └── css/
│       └── style.css          # Personalizzazioni grafiche e rifiniture UI
└── templates/
    ├── base.html              # Layout principale (navbar, notifiche flash, footer)
    ├── login.html             # Pagina di autenticazione con credenziali di prova
    ├── index.html             # Dashboard Home con KPI e collegamenti rapidi
    ├── gestione_dipendenti.html # Ricerca dipendenti e panoramica spese (Admin)
    ├── dettaglio_dipendente.html# Note spese dipendente e approvazione (Admin)
    └── profilo.html           # Gestione dati personali e invio note spese (Dipendente)
```
