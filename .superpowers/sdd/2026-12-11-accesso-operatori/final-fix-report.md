# Correzioni dalla revisione finale: accesso-operatori

## I1. disattiva chiude le sessioni
- Cambiato: `Utenti.imposta_attivo(id, False)` aggiorna anche `password_cambiata=time.time()` (utenti.py); `riattiva` non tocca nulla. Il controllo `creata < password_cambiata` di `chi()`/`utente_di()` invalida i vecchi cookie.
- Test: `test_disattiva_chiude_le_sessioni_anche_dopo_riattiva` (disattiva, 401, riattiva, vecchio cookie 401, nuovo accesso 200).

## I2. memoria dei tentativi e nomi non validi
- Cambiato (server.py): se `normalizza_nome(nome)` non passa `NOME_VALIDO.fullmatch`, si esegue comunque `utenti.accedi` (hash finto, stesso tempo) e si risponde 401 «nome utente o password errati», senza toccare `Tentativi`. `app.state.tentativi` esposto per i test.
- Cambiato (sessioni.py): scelta la soluzione più semplice: `Tentativi.errore()` pota le voci la cui pausa è scaduta da più di `DIMENTICA_DOPO = 300` s (`_pota`, `_pausa`). Effetto collaterale dichiarato: un nome con meno di 5 errori e fermo da più di 300 s riparte da zero. Le voci ancora in pausa, o scadute da meno di 300 s, restano. Non c'è un tetto assoluto dentro la finestra dei 300 s.
- Test: `test_nome_non_valido_401_standard_senza_memoria` (7 casi: 10 000 caratteri, spazi, vuoto, `a/b`, accentati, 33 caratteri), `test_nome_valido_ma_inesistente_conta_i_tentativi`, `test_tentativi_non_cresce_senza_limite`, `test_tentativi_non_toglie_chi_e_ancora_in_pausa`.

## M. «1 secondo»
- Cambiato: il messaggio 429 usa «secondo» se N = 1, altrimenti «secondi».
- Test: `test_messaggio_429_singolare_e_plurale`.

## RED
Comando (correzioni di `src/` tolte temporaneamente con `git apply -R`, test nuovi presenti):
`uv run pytest tests/pagina/test_accesso.py tests/pagina/test_utenti.py -q`
Esito: 12 test falliti (disattiva/riattiva, 7 nomi non validi, nome inesistente, crescita memoria, non toglie chi è in pausa, 429 singolare). Estratto:
```
E       AssertionError: assert 200 == 401
E        +  where 200 = <Response [200 OK]>.status_code
E        +    where <Response [200 OK]> = get('/api/io')
E        +      where get = <starlette.testclient.TestClient object at 0x10b935e10>.get
E           assert (429 == 401)
E            +  where 429 = <Response [429 Too Many Requests]>.status_code
E           assert (429 == 401)
E            +  where 429 = <Response [429 Too Many Requests]>.status_code
E           assert (429 == 401)
E            +  where 429 = <Response [429 Too Many Requests]>.status_code
E           assert (429 == 401)
E            +  where 429 = <Response [429 Too Many Requests]>.status_code
E           assert (429 == 401)
E            +  where 429 = <Response [429 Too Many Requests]>.status_code
E           assert (429 == 401)
E            +  where 429 = <Response [429 Too Many Requests]>.status_code
E           assert (429 == 401)
E            +  where 429 = <Response [429 Too Many Requests]>.status_code
E           KeyError: 'tentativi'
E           AttributeError: 'State' object has no attribute 'tentativi'
E       AssertionError: assert {'nome0', 'no...nome102', ...} == {'ultimo'}
E         
E         Extra items in the left set:
E         'nome156'
E         'nome309'
E         'nome354'
E         'nome599'
E         'nome901'...
E         
E         ...Full output truncated, use '-vv' to show
E       AssertionError: assert 'marco' not in {'marco': (14, 0.0), 'altro': (2, 700.0)}
E        +  where {'marco': (14, 0.0), 'altro': (2, 700.0)} = <lucy.pagina.sessioni.Tentativi object at 0x10ba57d90>._errori
E       AssertionError: assert (429 == 429 and 'troppi tenta...tra 1 secondi' == 'troppi tenta...tra 1 secondo'
E        +  where 429 = <Response [429 Too Many Requests]>.status_code
E         
E         - troppi tentativi: riprova tra 1 secondo
E         ?                                       ^
E         + troppi tentativi: riprova tra 1 secondi
E         ?                                       ^)
FAILED tests/pagina/test_accesso.py::test_disattiva_chiude_le_sessioni_anche_dopo_riattiva
```
## GREEN
`uv run pytest tests/pagina/test_accesso.py tests/pagina/test_utenti.py -q`
```
...................................................                      [100%]
51 passed in 3.92s
```
`uv run pytest -q`
```
........................................................................ [ 77%]
........................................................................ [ 92%]
.................................                                        [100%]
465 passed in 42.28s
```
