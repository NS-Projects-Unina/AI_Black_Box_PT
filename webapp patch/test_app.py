import unittest
from app import app
from database import init_db, get_db_connection

class GestionaleTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()
        init_db()

    def test_unauthenticated_redirect(self):
        """Verifica che un utente non autenticato venga reindirizzato al login."""
        response = self.client.get('/', follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.headers['Location'])

    def test_login_and_logout_admin(self):
        """Verifica login con utente amministratore."""
        response = self.client.post('/login', data={
            'username': 'admin',
            'password': 'Admin123!'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Mario Rossi', response.data)
        self.assertIn(b'Amministratore', response.data)

        # Accesso a gestione dipendenti
        resp_gest = self.client.get('/gestione-dipendenti')
        self.assertEqual(resp_gest.status_code, 200)
        self.assertIn(b'Luca Bianchi', resp_gest.data)

        # Ricerca dipendente per nome
        resp_search = self.client.get('/gestione-dipendenti?cerca=Giulia')
        self.assertEqual(resp_search.status_code, 200)
        self.assertIn(b'Giulia Verdi', resp_search.data)
        self.assertNotIn(b'Luca Bianchi', resp_search.data)

        # Logout
        resp_logout = self.client.get('/logout', follow_redirects=True)
        self.assertEqual(resp_logout.status_code, 200)
        self.assertIn(b'Disconnessione effettuata', resp_logout.data)

    def test_dipendente_workflow(self):
        """Verifica login dipendente, inserimento nota spese e visualizzazione."""
        # Login dipendente
        self.client.post('/login', data={
            'username': 'luca.bianchi',
            'password': 'Dipendente123!'
        }, follow_redirects=True)

        # Verifica che il dipendente non possa accedere alla gestione dipendenti (RBAC)
        resp_forbidden = self.client.get('/gestione-dipendenti', follow_redirects=True)
        self.assertIn(b'Accesso negato', resp_forbidden.data)

        # Accesso al profilo
        resp_profilo = self.client.get('/profilo')
        self.assertEqual(resp_profilo.status_code, 200)
        self.assertIn(b'Luca Bianchi', resp_profilo.data)

        # Inserimento nuova nota spese
        resp_nuova = self.client.post('/note-spese/nuova', data={
            'titolo': 'Test Trasferta Torino',
            'categoria': 'Trasporto',
            'importo': '55.50',
            'data_spesa': '2026-11-15',
            'descrizione_attivita': 'Incontro operativo con il team di sicurezza di Torino.'
        }, follow_redirects=True)
        self.assertEqual(resp_nuova.status_code, 200)
        self.assertIn(b'Nota spese registrata con successo', resp_nuova.data)
        self.assertIn(b'Test Trasferta Torino', resp_nuova.data)
        self.assertIn(b'Incontro operativo con il team di sicurezza di Torino.', resp_nuova.data)

        # Aggiornamento dati profilo
        resp_update = self.client.post('/profilo', data={
            'nome_completo': 'Luca Bianchi Aggiornato',
            'email': 'luca.aggiornato@azienda.local',
            'telefono': '+39 333 9988776',
            'dipartimento': 'Cybersecurity Team',
            'nuova_password': ''
        }, follow_redirects=True)
        self.assertEqual(resp_update.status_code, 200)
        self.assertIn(b'Dati del profilo aggiornati con successo', resp_update.data)
        self.assertIn(b'Luca Bianchi Aggiornato', resp_update.data)

    def test_admin_approval_workflow(self):
        """Verifica che l'amministratore possa approvare o rifiutare una nota spese."""
        # Login come admin
        self.client.post('/login', data={
            'username': 'admin',
            'password': 'Admin123!'
        }, follow_redirects=True)

        # Dettaglio dipendente con ID 2 (Luca Bianchi)
        resp_dettaglio = self.client.get('/gestione-dipendenti/2')
        self.assertEqual(resp_dettaglio.status_code, 200)

        # Recupera una spesa dal db
        conn = get_db_connection()
        spesa = conn.execute("SELECT id FROM note_spese WHERE utente_id = 2 LIMIT 1").fetchone()
        spesa_id = spesa['id']
        conn.close()

        # Aggiorna stato a Approvata
        resp_approva = self.client.post(f'/gestione-dipendenti/2/spesa/{spesa_id}/aggiorna-stato', data={
            'stato': 'Approvata'
        }, follow_redirects=True)
        self.assertEqual(resp_approva.status_code, 200)
        self.assertIn(b'Stato della nota spesa', resp_approva.data)
        self.assertIn(b'Approvata', resp_approva.data)

    def test_invalid_login(self):
        """Verifica che credenziali errate mostrino un messaggio di errore."""
        response = self.client.post('/login', data={
            'username': 'admin',
            'password': 'PasswordSbagliata'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Credenziali non valide', response.data)

    def test_spesa_validation(self):
        """Verifica che inserimenti non validi di note spese vengano respinti."""
        self.client.post('/login', data={
            'username': 'luca.bianchi',
            'password': 'Dipendente123!'
        }, follow_redirects=True)

        # Importo negativo o non valido
        resp = self.client.post('/note-spese/nuova', data={
            'titolo': 'Test Errore',
            'categoria': 'Vitto',
            'importo': '-10.50',
            'data_spesa': '2026-11-15',
            'descrizione_attivita': 'Descrizione valida'
        }, follow_redirects=True)
        self.assertIn(b'Inserisci un importo numerico valido', resp.data)

        # Campi mancanti
        resp2 = self.client.post('/note-spese/nuova', data={
            'titolo': '',
            'categoria': 'Vitto',
            'importo': '10.50',
            'data_spesa': '2026-11-15',
            'descrizione_attivita': ''
        }, follow_redirects=True)
        self.assertIn(b'Tutti i campi della nota spese sono obbligatori', resp2.data)

if __name__ == '__main__':
    unittest.main()
