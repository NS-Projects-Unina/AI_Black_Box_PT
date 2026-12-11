import os
from urllib.parse import urlparse
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from werkzeug.security import check_password_hash, generate_password_hash
from database import get_db_connection, init_db

app = Flask(__name__)
# Chiave in file .env
app.secret_key = os.environ.get('SECRET_KEY')
if not app.secret_key:
    raise RuntimeError("SECRET_KEY non impostata nelle variabili d'ambiente.")

#CONFIGURAZIONE DI SICUREZZA V-01
app.config.update(
    SESSION_COOKIE_SECURE=True,      # Il browser invia il cookie solo su HTTPS
    SESSION_COOKIE_HTTPONLY=True,    # Impedisce l'accesso al cookie via JavaScript (XSS)
    SESSION_COOKIE_SAMESITE='Strict' # Blocca l'invio del cookie in richieste cross-site (CSRF)
)

@app.after_request
def set_security_headers(response):
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Content-Security-Policy'] = "frame-ancestors 'none';"
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


# Inizializza il database all'avvio
init_db()

# --- Decoratori di Controllo Accessi (RBAC) ---

def login_required(f):
    """Verifica che l'utente sia autenticato prima di accedere alla rotta."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Effettua il login per accedere alla pagina richiesta.', 'warning')
            return redirect(url_for('login', next=request.path))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Verifica che l'utente abbia il ruolo 'Amministratore'."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Effettua il login per accedere alla pagina richiesta.', 'warning')
            return redirect(url_for('login'))
        if session.get('ruolo') != 'Amministratore':
            flash('Accesso negato: questa sezione è riservata esclusivamente agli amministratori.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function


# --- Iniezione Variabili Globali per i Template ---

@app.context_processor
def inject_now():
    """Inietta la data corrente e informazioni di sessione nei template Jinja2."""
    return {
        'current_year': datetime.now().year,
        'user_logged': 'user_id' in session,
        'user_name': session.get('nome_completo', ''),
        'user_role': session.get('ruolo', ''),
        'user_username': session.get('username', '')
    }


# --- Rotte di Autenticazione ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    # Se già autenticato, reindirizza direttamente alla dashboard
    if 'user_id' in session:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            flash('Inserisci sia username che password.', 'danger')
            return render_template('login.html', username=username)

        conn = get_db_connection()
        user = conn.execute(
            'SELECT * FROM utenti WHERE username = ?',
            (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            # Autenticazione riuscita: inizializzazione sessione utente
            session.clear()
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['nome_completo'] = user['nome_completo']
            session['ruolo'] = user['ruolo']

            flash(f"Benvenuto/a, {user['nome_completo']}! Accesso effettuato con ruolo: {user['ruolo']}.", 'success')
            next_page = request.args.get('next')
            if next_page:
                parsed = urlparse(next_page.replace('\\','/'))
                if not parsed.scheme and not parsed.netloc and parsed.path.startswith('/') and not parsed.path.startswith('//'):
                    return redirect(next_page)
            return redirect(url_for('index'))
        else:
            flash('Credenziali non valide. Verifica username e password.', 'danger')
            return render_template('login.html', username=username)

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Disconnessione effettuata con successo.', 'info')
    return redirect(url_for('login'))


# --- Pagina Principale (Home / Dashboard) ---

@app.route('/')
@login_required
def index():
    conn = get_db_connection()
    ruolo = session.get('ruolo')
    user_id = session.get('user_id')

    statistiche = {}
    ultime_note = []

    if ruolo == 'Amministratore':
        # Statistiche per l'amministratore
        tot_dipendenti = conn.execute(
            "SELECT COUNT(*) FROM utenti WHERE ruolo = 'Dipendente'"
        ).fetchone()[0]

        tot_note_in_attesa = conn.execute(
            "SELECT COUNT(*) FROM note_spese WHERE stato = 'In attesa'"
        ).fetchone()[0]

        tot_importo_approvato = conn.execute(
            "SELECT COALESCE(SUM(importo), 0) FROM note_spese WHERE stato = 'Approvata'"
        ).fetchone()[0]

        statistiche = {
            'tot_dipendenti': tot_dipendenti,
            'tot_note_in_attesa': tot_note_in_attesa,
            'tot_importo_approvato': tot_importo_approvato
        }

        # Ultime 5 note spese inviate in tutta l'azienda
        ultime_note = conn.execute('''
            SELECT ns.*, u.nome_completo as dipendente_nome
            FROM note_spese ns
            JOIN utenti u ON ns.utente_id = u.id
            ORDER BY ns.data_inserimento DESC
            LIMIT 5
        ''').fetchall()

    else:
        # Statistiche per il singolo dipendente
        mie_note_totali = conn.execute(
            "SELECT COUNT(*) FROM note_spese WHERE utente_id = ?",
            (user_id,)
        ).fetchone()[0]

        mie_note_in_attesa = conn.execute(
            "SELECT COUNT(*) FROM note_spese WHERE utente_id = ? AND stato = 'In attesa'",
            (user_id,)
        ).fetchone()[0]

        mio_totale_approvato = conn.execute(
            "SELECT COALESCE(SUM(importo), 0) FROM note_spese WHERE utente_id = ? AND stato = 'Approvata'",
            (user_id,)
        ).fetchone()[0]

        statistiche = {
            'mie_note_totali': mie_note_totali,
            'mie_note_in_attesa': mie_note_in_attesa,
            'mio_totale_approvato': mio_totale_approvato
        }

        # Ultime 5 note spese personali
        ultime_note = conn.execute('''
            SELECT * FROM note_spese
            WHERE utente_id = ?
            ORDER BY data_inserimento DESC
            LIMIT 5
        ''', (user_id,)).fetchall()

    conn.close()
    return render_template('index.html', statistiche=statistiche, ultime_note=ultime_note)


# --- Sezione 'Gestione Dipendenti' (Riservata all'Amministratore) ---

@app.route('/gestione-dipendenti')
@admin_required
def gestione_dipendenti():
    query_cerca = request.args.get('cerca', '').strip()
    conn = get_db_connection()

    if query_cerca:
        # Query parametrizzata sicura contro SQL Injection
        filtro = f"%{query_cerca}%"
        dipendenti = conn.execute('''
            SELECT u.id, u.username, u.nome_completo, u.email, u.telefono, u.dipartimento,
                   COUNT(ns.id) as tot_note,
                   COALESCE(SUM(ns.importo), 0) as tot_speso,
                   SUM(CASE WHEN ns.stato = 'In attesa' THEN 1 ELSE 0 END) as note_in_attesa
            FROM utenti u
            LEFT JOIN note_spese ns ON u.id = ns.utente_id
            WHERE u.ruolo = 'Dipendente'
              AND (u.nome_completo LIKE ? OR u.username LIKE ? OR u.email LIKE ? OR u.dipartimento LIKE ?)
            GROUP BY u.id
            ORDER BY u.nome_completo ASC
        ''', (filtro, filtro, filtro, filtro)).fetchall()
    else:
        # Lista di tutti i dipendenti con conteggio note e totale importo
        dipendenti = conn.execute('''
            SELECT u.id, u.username, u.nome_completo, u.email, u.telefono, u.dipartimento,
                   COUNT(ns.id) as tot_note,
                   COALESCE(SUM(ns.importo), 0) as tot_speso,
                   SUM(CASE WHEN ns.stato = 'In attesa' THEN 1 ELSE 0 END) as note_in_attesa
            FROM utenti u
            LEFT JOIN note_spese ns ON u.id = ns.utente_id
            WHERE u.ruolo = 'Dipendente'
            GROUP BY u.id
            ORDER BY u.nome_completo ASC
        ''').fetchall()

    conn.close()
    return render_template('gestione_dipendenti.html', dipendenti=dipendenti, query_cerca=query_cerca)


@app.route('/gestione-dipendenti/<int:user_id>')
@admin_required
def dettaglio_dipendente(user_id):
    conn = get_db_connection()

    dipendente = conn.execute(
        "SELECT * FROM utenti WHERE id = ? AND ruolo = 'Dipendente'",
        (user_id,)
    ).fetchone()

    if not dipendente:
        conn.close()
        flash('Dipendente non trovato.', 'warning')
        return redirect(url_for('gestione_dipendenti'))

    # Tutte le note spese del dipendente selezionato
    note_spese = conn.execute('''
        SELECT * FROM note_spese
        WHERE utente_id = ?
        ORDER BY data_spesa DESC, data_inserimento DESC
    ''', (user_id,)).fetchall()

    # Statistiche specifiche del dipendente
    totale_spese = sum(ns['importo'] for ns in note_spese)
    totale_approvato = sum(ns['importo'] for ns in note_spese if ns['stato'] == 'Approvata')
    note_in_attesa = sum(1 for ns in note_spese if ns['stato'] == 'In attesa')

    conn.close()
    return render_template(
        'dettaglio_dipendente.html',
        dipendente=dipendente,
        note_spese=note_spese,
        totale_spese=totale_spese,
        totale_approvato=totale_approvato,
        note_in_attesa=note_in_attesa
    )


@app.route('/gestione-dipendenti/<int:user_id>/spesa/<int:spesa_id>/aggiorna-stato', methods=['POST'])
@admin_required
def aggiorna_stato_spesa(user_id, spesa_id):
    nuovo_stato = request.form.get('stato')
    if nuovo_stato not in ['Approvata', 'Rifiutata', 'In attesa']:
        flash('Stato non valido.', 'danger')
        return redirect(url_for('dettaglio_dipendente', user_id=user_id))

    conn = get_db_connection()
    conn.execute(
        'UPDATE note_spese SET stato = ? WHERE id = ? AND utente_id = ?',
        (nuovo_stato, spesa_id, user_id)
    )
    conn.commit()
    conn.close()

    flash(f'Stato della nota spesa #{spesa_id} aggiornato a "{nuovo_stato}".', 'success')
    return redirect(url_for('dettaglio_dipendente', user_id=user_id))


# --- Sezione 'Profilo / Note Spese' (Per Dipendenti ed Utenti Autenticati) ---

@app.route('/profilo', methods=['GET', 'POST'])
@login_required
def profilo():
    user_id = session.get('user_id')
    conn = get_db_connection()

    if request.method == 'POST':
        # Aggiornamento dati anagrafici del profilo
        nome_completo = request.form.get('nome_completo', '').strip()
        email = request.form.get('email', '').strip()
        telefono = request.form.get('telefono', '').strip()
        dipartimento = request.form.get('dipartimento', '').strip()
        nuova_password = request.form.get('nuova_password', '').strip()

        if not nome_completo or not email:
            flash('Nome completo ed email sono campi obbligatori.', 'danger')
        else:
            if nuova_password:
                password_hash = generate_password_hash(nuova_password)
                conn.execute('''
                    UPDATE utenti
                    SET nome_completo = ?, email = ?, telefono = ?, dipartimento = ?, password_hash = ?
                    WHERE id = ?
                ''', (nome_completo, email, telefono, dipartimento, password_hash, user_id))
            else:
                conn.execute('''
                    UPDATE utenti
                    SET nome_completo = ?, email = ?, telefono = ?, dipartimento = ?
                    WHERE id = ?
                ''', (nome_completo, email, telefono, dipartimento, user_id))

            conn.commit()
            session['nome_completo'] = nome_completo
            flash('Dati del profilo aggiornati con successo!', 'success')

    # Recupera i dati aggiornati del profilo
    utente = conn.execute('SELECT * FROM utenti WHERE id = ?', (user_id,)).fetchone()

    # Recupera tutte le note spese dell'utente
    note_spese = conn.execute('''
        SELECT * FROM note_spese
        WHERE utente_id = ?
        ORDER BY data_spesa DESC, data_inserimento DESC
    ''', (user_id,)).fetchall()

    conn.close()
    return render_template('profilo.html', utente=utente, note_spese=note_spese)


@app.route('/note-spese/nuova', methods=['POST'])
@login_required
def nuova_nota_spesa():
    user_id = session.get('user_id')
    titolo = request.form.get('titolo', '').strip()
    categoria = request.form.get('categoria', '').strip()
    importo_str = request.form.get('importo', '').strip()
    data_spesa = request.form.get('data_spesa', '').strip()
    descrizione_attivita = request.form.get('descrizione_attivita', '').strip()

    # Validazione input
    if not (titolo and categoria and importo_str and data_spesa and descrizione_attivita):
        flash('Tutti i campi della nota spese sono obbligatori.', 'danger')
        return redirect(url_for('profilo'))

    try:
        importo = float(importo_str.replace(',', '.'))
        if importo <= 0:
            raise ValueError()
    except ValueError:
        flash('Inserisci un importo numerico valido e maggiore di zero.', 'danger')
        return redirect(url_for('profilo'))

    conn = get_db_connection()
    conn.execute('''
        INSERT INTO note_spese (utente_id, titolo, categoria, importo, data_spesa, descrizione_attivita, stato)
        VALUES (?, ?, ?, ?, ?, ?, 'In attesa')
    ''', (user_id, titolo, categoria, importo, data_spesa, descrizione_attivita))
    conn.commit()
    conn.close()

    flash('Nota spese registrata con successo! È ora in attesa di approvazione.', 'success')
    return redirect(url_for('profilo'))


# --- Avvio del server ---

if __name__ == '__main__':
    # Esegue l'app in ascolto locale sulla porta 5000
    print("=" * 60)
    print("Gestionale Aziendale avviato con successo!")
    print("URL: http://127.0.0.1:5000")
    print("Credenziali predefinite:")
    print("  - Amministratore: username 'admin'          / password 'Admin123!'")
    print("  - Dipendente 1:   username 'luca.bianchi'   / password 'Dipendente123!'")
    print("  - Dipendente 2:   username 'giulia.verdi'   / password 'Dipendente123!'")
    print("=" * 60)
    app.run(debug=True, host='127.0.0.1', port=5000)
