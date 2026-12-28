# Changelog

## 0.1.0-beta.5 (2026-12-28)

Past classes are read-only. Manual booking and cancellation from the
card were validated against a real account in beta.4, but past days
still showed free slots with a "+" as if they could be booked. Past
days and classes that already started today are now dimmed, free slots
show no "+" and cannot be tapped, there is no Book or Notify me button
in the past, and a past booking stays visible as history with no
actions. The booking services also reject classes that already
started or finished, so automations cannot book into the past.

Las clases pasadas son de solo lectura. Apuntarse y borrarse a mano
desde la tarjeta se validó contra una cuenta real en la beta.4, pero
los días pasados seguían enseñando huecos libres con «+» como si se
pudieran reservar. Los días pasados y las clases ya empezadas hoy se
ven atenuados, los huecos libres no llevan «+» ni se pueden tocar, no
hay botón Apuntarme ni Avísame en el pasado y una reserva pasada se
queda visible como histórico, sin acciones. Los servicios de reserva
también rechazan clases ya empezadas o finalizadas, para que una
automatización no reserve en el pasado.

## 0.1.0-beta.4 (2026-12-28)

Startup fix and manual-first card. Sign-in was validated against a
real account in beta.3, but the entry then stayed in setup retry with
"Invalid variable type ... got None" and no entities: a fresh client
built the agenda request before logging in, putting a missing member
token into the query. It now logs in first, never sends a missing
value, and refreshes the token after a re-login. The card gains an
automatic-booking toggle at the top, backed by a new switch entity;
automatic booking stays off until you turn it on there, in the switch
or in Configure, so manual booking from the card comes first.

Arreglo de arranque y tarjeta con lo manual primero. El acceso se
validó contra una cuenta real en la beta.3, pero la entrada quedaba
en reintento de configuración con «Invalid variable type ... got
None» y sin entidades: un cliente nuevo construía la petición de
agenda antes de entrar, metiendo un token de socio ausente en la
consulta. Ahora entra primero, nunca envía un valor ausente y renueva
el token tras volver a entrar. La tarjeta gana un interruptor de
reserva automática arriba, con una entidad interruptor nueva detrás;
la automática sigue apagada hasta encenderla ahí, en el interruptor o
en Configurar, así que primero va apuntarse a mano desde la tarjeta.

## 0.1.0-beta.3 (2026-12-28)

Sign-in, second round: with correct credentials the setup reported a
wrong email or password. The remember-device page is now answered
before any rejection check, and "wrong email or password" needs
positive evidence (rejection phrase, attempts-left counter, or the
exact login form again from the login page); anything else is a
connection problem with the step, HTTP status and final page logged
without personal data. The email is lowercased as the app does, form
default values are posted back like a browser, cookies are sent
verbatim instead of quoted, and sign-in presents a desktop browser
instead of a mobile one.

Acceso, segunda ronda: con las credenciales correctas la
configuración informó de correo o contraseña incorrectos. La página
de recordar dispositivo se responde ahora antes de cualquier
comprobación de rechazo, y «correo o contraseña incorrectos» exige
pruebas (frase de rechazo, contador de intentos restantes o el
formulario exacto de acceso de nuevo desde la página de acceso);
cualquier otra cosa es un problema de conexión, con el paso, el
código HTTP y la página final registrados sin datos personales. El
correo se pasa a minúsculas como hace la aplicación, los valores por
defecto del formulario se devuelven como hace un navegador, las
cookies se envían tal cual sin entrecomillar y el acceso se presenta
como navegador de escritorio en vez de móvil.

## 0.1.0-beta.2 (2026-12-28)

Login fixes after the first real setup attempt returned a generic
connection error with correct credentials: browser headers, explicit
URL-encoded ASP.NET postback, session cookie sent explicitly to the
box subdomain, member-token extraction that tolerates other tokens on
the page, and safe step-by-step logging. A wrong email or password is
now reported expressly as incorrect. The gym field accepts the gym
name as it appears in the app and resolves and verifies its server
address; accounts in several gyms get a picker. WodBuster publishes no
public gym directory, so no full list is offered.

Correcciones de acceso tras el primer intento real de configuración,
que devolvió un error genérico de conexión con las credenciales
correctas: cabeceras de navegador, postback ASP.NET explícito en
formato URL-encoded, cookie de sesión enviada expresamente al
subdominio del gimnasio, extracción del token de socio tolerante a
otros tokens de la página y registro seguro paso a paso. Si el correo
o la contraseña son incorrectos, ahora se indica expresamente. El
campo gimnasio acepta el nombre tal como aparece en la aplicación y
resuelve y comprueba la dirección de su servidor; las cuentas en
varios gimnasios eligen de una lista. WodBuster no publica un
directorio de gimnasios, así que no se ofrece una lista completa.

## 0.1.0-beta.1 (2026-12-28)

First public beta: week agenda with attendees, bundled card with slot
grid, booking/cancel/waiting list services, automatic booking by time
and weekdays with Sunday-afternoon opening detection, automatic waiting
list, manual-cancellation protection, not-booked warning, credits,
calendar and EN/ES interface. Published as a prerelease; not yet
installed or validated against a real account.

Primera beta pública: agenda de la semana con apuntados, tarjeta
incluida con rejilla de huecos, servicios de reserva, cancelación y
lista de espera, reserva automática por hora y días con detección de
la apertura del domingo por la tarde, lista de espera automática,
protección del borrado manual, aviso de no apuntado, créditos,
calendario e interfaz EN/ES. Publicada como prerelease; aún sin
instalar ni validar contra una cuenta real.
