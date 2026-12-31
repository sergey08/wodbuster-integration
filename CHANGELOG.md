# Changelog

Las notas de versión se publican solo en español (decisión de Iván,
28-12-2026: WodBuster se usa prácticamente solo en España; el README
queda solo en inglés). Las entradas anteriores bilingües se conservan
como histórico.

## 0.5.0-beta.1 (2026-12-31)

Beta: la lista de espera coge la plaza sola. Si estás en lista de
espera de una clase y en un refresco de agenda queda una plaza
libre, la integración te apunta directamente y te avisa con una
notificación persistente en tu idioma (día, hora y actividad),
disparando el evento `wodbuster_waitlist_booked` para
automatizaciones. Con otra reserva ese día no la mueve sola,
porque no se puede saber qué elegiste después: avisa de que hay
plaza (`wodbuster_waitlist_spot_free`) y decides desde la
tarjeta. Si WodBuster rechaza, avisa
(`wodbuster_waitlist_failed`), verifica el estado en agenda
fresca y no reintenta en bucle (espera de 15 minutos). La
tarjeta lo enseña en la clase en espera, salir sigue siendo
manual y se puede desactivar en las opciones; por defecto
activado. 131 tests offline. Notas solo en español, README solo
en inglés.

## 0.4.2 (2026-12-30)

Estable: segunda ronda de correcciones de Frenck en la PR
hacs/default#17502 sobre la 0.4.1, validada por Iván el
30-12-2026 («funciona») tras la beta.1. La reautenticación ya no
reenvía la contraseña antigua, el inicio de sesión no se llama a
sí mismo si la comprobación final es rechazada, el reintento de
servicios usa el token de socio nuevo conservando el identificador
de clase en reservas, y la hora local sale de dt_util.now() sin
ZoneInfo en código async. README solo en inglés, notas solo en
español.

## 0.4.2-beta.1 (2026-12-30)

Beta: segunda ronda de correcciones de Frenck en la PR
hacs/default#17502 sobre la 0.4.1. La reautenticación ya no
reenvía la contraseña antigua desde el listener de actualización,
el inicio de sesión no se llama a sí mismo si la comprobación
final es rechazada, el reintento de servicios usa el token de
socio nuevo conservando el identificador de clase en reservas, y
la hora local sale de dt_util.now() sin ZoneInfo en código async.
123 tests offline. Notas solo en español, README solo en inglés.

## 0.4.1 (2026-12-30)

Estable: las seis correcciones de la revisión de Frenck en la PR
hacs/default#17502, validadas por Iván el 30-12-2026 («Todo
correcto») tras la beta.1. Sesión propia por entrada, reautenticación
ante contraseña rechazada, escapado HTML completo en la tarjeta,
campos time/activity en la acción book con la descripción del
movimiento corregida, identificador de clase conservado al renovar
sesión y timeouts capturados. README solo en inglés, notas solo en
español.

## 0.4.1-beta.1 (2026-12-30)

Beta: las seis correcciones de la revisión de Frenck en la PR
hacs/default#17502. Sesión propia por entrada con jar dummy,
ConfigEntryAuthFailed y reautenticación ante contraseña
rechazada, escapado HTML completo en la tarjeta, campos
time/activity en la acción book y descripción del movimiento
corregida, identificador de clase conservado al renovar sesión,
timeouts capturados en los tres sitios señalados y versión del
README actualizada. 119 tests offline. Notas solo en español,
README solo en inglés.

## 0.4.0 (2026-12-29)

Estable: varias cuentas y editor gráfico completo, validada por
Iván el 29-12-2026 («Liberamos») tras la beta.1. Selector de
cuenta y gimnasio en el editor visual de la tarjeta, título,
mostrar apuntados y mostrar reserva automática, todo gráfico sin
tocar YAML. Cada tarjeta usa solo la agenda, el plan, el
interruptor y el panel de prerreserva de su cuenta. README solo
en inglés, notas solo en español, captura sin gente reutilizada.

## 0.4.0-beta.1 (2026-12-29)

Beta: varias cuentas y editor gráfico completo. Iván preguntó si
puede añadir integraciones de diferentes usuarios y aceptó el
selector en la tarjeta, aclarando que el editor era muy sencillo
y que siempre sea gráfico, sin llegar a tocar el YAML. La
integración ya permitía varias entradas, una por usuario y
gimnasio; ahora cada entidad lleva la identidad estable de su
cuenta y una etiqueta que distingue usuarios del mismo gimnasio
sin enseñar el correo. El editor visual de la tarjeta tiene
selector de cuenta y gimnasio, título personalizado, mostrar
apuntados sí/no y mostrar la reserva automática sí/no, cada
opción con su explicación, en español e inglés. La tarjeta usa
solo la agenda, el plan, el interruptor y el panel de
prerreserva de la cuenta elegida, y sus servicios van siempre
contra esa entrada. Con una sola cuenta no hay que elegir nada;
con varias y sin elección, la tarjeta pide elegir en el editor
en vez de mezclar agendas. Las tarjetas actuales sin selector y
con filtro de entidades manual siguen funcionando. README solo
en inglés enseñando la vía gráfica, sin YAML para el uso normal.

## 0.3.0 (2026-12-29)

Estable, validada en real por Iván («Pinta bien. Libera»).
Prerreserva en dos modos, «Misma hora» con días marcados o «Por
días» con hora y marca de prerreservar por día, configurable
desde la tarjeta con el panel Configurar junto al interruptor y
reflejada en las opciones de la integración. Revisión de la
apertura de semana el domingo automática u hora fija con
reintentos y aviso. Resumen del horario junto al interruptor.
El combo de horas del panel ya no se cierra al abrirlo. Captura
sin gente reutilizada: Chromium sigue fallando en este entorno.

## 0.3.0-beta.3 (2026-12-29)

Beta: corrección del panel de prerreserva tras probarlo Iván. El
combo de horas se cerraba al abrirlo porque cada actualización de
estado re-renderizaba la tarjeta entera y reconstruía el DOM con
el desplegable nativo abierto; mientras el panel está abierto ya
no se re-renderiza, y la agenda se refresca al guardar o cancelar.
En «Por días» cada día lleva ahora marca explícita de prerreservar
o no, además de su hora: día sin marcar no prerreserva, su hora
queda deshabilitada pero visible y se conserva para cuando se
vuelva a marcar. Migración: días con hora vienen marcados y los
apagados sin marcar. Resumen y automática respetan las marcas.
Textos ES/EN.

## 0.3.0-beta.2 (2026-12-29)

Beta: la prerreserva se configura en la tarjeta, como pidió Iván
(«Configurar eso mejor en la tarjeta que en la integración»).
Botón Configurar junto al interruptor que abre un panel sin salir
de la agenda: modo «Misma hora» con días marcados o «Por días» con
una hora por día y apagado, desplegables con las horas reales de la
agenda, revisión del domingo automática u hora fija, guardar y
cancelar, textos ES/EN y sin barra lateral en móvil. Servicio nuevo
wodbuster.set_auto_booking que valida y guarda en las opciones de
la entrada, así Configurar refleja lo guardado desde la tarjeta y
al revés; se aplica en vivo sin recargar la entrada ni reiniciar.
El borrador del panel sobrevive a los refrescos de agenda. La
automática respeta lo guardado igual que antes. Captura con el
panel abierto pendiente: Chromium sigue fallando en este entorno,
se reutiliza la captura sin gente.

## 0.3.0-beta.1 (2026-12-29)

Beta: prerreserva en dos modos, como pidió Iván. «Misma hora» (la
hora fija y los días marcados de siempre) o «Por días» (cada día de
lunes a domingo con su hora, vacío = apagado), configurable en las
opciones con migración limpia: quien tenía L-V 14:15 lo conserva.
La automática respeta el modo en todo: apertura de semana, lista de
espera si está llena, aviso si no estás apuntado, borrado manual que
impide re-reservar ese día y nunca mover una reserva manual. Junto
al interruptor de la tarjeta se ve el resumen («L-V 14:15 · Domingo:
automático» o «L 14:15 · X 18:30 · V 14:15»); la edición queda en
las opciones. Apertura del domingo configurable: «Automático»
(sondeo el domingo por la tarde hasta detectar la semana nueva, por
defecto) o «Hora fija el domingo» (a esa hora revisa y prerreserva,
reintenta cada 5 minutos durante dos horas y avisa si no lo
consigue).

## 0.2.0 (2026-12-29)

Estable, validada en real por Iván («ahora sí funciona»): foto de
apuntado ampliada con nombre y flechas para cambiar entre los de la
misma clase, plazas ocupadas/totales junto a la hora, «Cambiar a
esta hora» en todas las demás clases del día cuando ya hay una
reserva, e icono nuevo W neón. El cambio de hora funciona como lo
hace la app: comprueba plazas libres en agenda fresca, borra la
anterior, reserva la nueva enseguida y, si fallara, recupera la
anterior al momento diciendo el estado verificado. Clase
identificada por fecha, hora y actividad, no solo por el token que
rota en cada carga. Mensajes en el idioma de Home Assistant.
Instalación revisada en el README (solo inglés) y proyecto enviado
al catálogo por defecto del Marketplace, pendiente de revisión.

## 0.2.0-beta.8 (2026-12-29)

Beta: corrección del cambio de hora rechazado en real (beta.7):
WodBuster no deja reservar una segunda clase el mismo día mientras
existe la primera, así que reservar la nueva antes de borrar la
anterior no vale. Los parámetros de Calendario_Mover no se
pudieron verificar sin adivinar contra una cuenta real (la app
Android es un WebView sin esos textos, la web pública del box no
trae el JS de reservas y ningún proyecto público los documenta).
El cambio ahora: comprueba plazas libres en agenda fresca, borra
la reserva anterior, reserva la nueva enseguida y verifica; si
reservar falla, recupera la anterior al momento y dice el estado
verificado, con el motivo concreto de WodBuster cuando lo da. Si
ni la recuperación entra, aviso urgente en español. La
confirmación de la tarjeta explica el orden con las dos horas.
Clase nueva llena: no se toca la reserva actual. Tests del nuevo
orden, de la recuperación y del aviso urgente.

## 0.2.0-beta.7 (2026-12-29)

Beta: corrección del fallo real tras el cambio de hora: la reserva
nueva entraba, pero la tarjeta enseñaba «expected a dictionary, but
got NoneType» porque los envoltorios de servicio no devolvían el
diccionario de respuesta. Ahora book, cancel, waitlist_join,
waitlist_leave y refresh devuelven siempre un diccionario, también
en ya-apuntado y éxito parcial. Mensajes en el idioma de Home
Assistant, sin inglés crudo: «Ya estás apuntado a las 14:15» y, si
algo falla tras entrar la acción, el estado real verificado tras
refrescar. Tests de respuesta en todos los caminos.

## 0.2.0-beta.6 (2026-12-29)

Beta: corrección del fallo real al cambiar de hora («Class …
not found» con el token crudo). El identificador de clase de
WodBuster rota en cada carga de agenda; la tarjeta ahora manda
también fecha, hora y actividad, y el servicio localiza la clase
por esa identidad estable tras refrescar. Igual en reserva,
cancelación, lista de espera, movimiento y automática: las
cancelaciones manuales se recuerdan por fecha+hora+actividad.
Error de clase no encontrada en el idioma de Home Assistant y sin
token. Tests de regresión con ID rotado entre tarjeta y refresco.

## 0.2.0-beta.5 (2026-12-29)

Beta: aclaración confirmada por Iván —«si ya estoy apuntado a una,
el resto son todo cambiables a esta hora»—: con una reserva ese
día, todas las demás clases muestran «Cambiar a esta hora», vengan
con estado Cambiable o Inscribible, con confirmación de las dos
horas y movimiento seguro. Sin reserva ese día, «Apuntarme» normal.
Era ya el comportamiento de la beta.4; esta beta lo deja explícito
en notas, README y tests. Icono nuevo verificado en el zip de la
beta.4: PNG brand idénticos a la opción 4 elegida (W neón).

## 0.2.0-beta.4 (2026-12-29)

Beta: corrección del estado real «Cambiable» de WodBuster, visto en
real cuando ya estás apuntado a otra hora ese día y la clase tiene
plazas libres: la tarjeta no ofrecía botón ni huecos pulsables.
Ahora muestra «Cambiar a esta hora» y huecos libres pulsables, con
el flujo de movimiento existente (confirmación con las dos horas,
reservar primero la nueva, verificar y borrar la anterior; nunca
sin reserva). Sin reserva previa ese día, botón «Apuntarme» normal.
Un estado desconocido con plazas libres se explica en la tarjeta y
se registra en el log una vez, sin datos personales. La automática
nunca mueve ni duplica una reserva manual existente: si ya estás
apuntado ese día, no actúa.

## 0.2.0-beta.3 (2026-12-29)

Beta: icono nuevo elegido por Iván entre seis opciones, en el estilo
de sus otros desarrollos: W neón grande con discos lima en los
extremos, como una barra. Brand completo regenerado (icon 256,
icon@2x 512, logo 500×200 y logo@2x 1000×400). Sin cambios
funcionales; incluye las flechas del visor y las plazas de la beta.2.

## 0.2.0-beta.2 (2026-12-29)

Beta: flechas izquierda/derecha en el visor de foto para cambiar entre
los apuntados de la misma clase, con nombre actualizado, contador
(3/12), teclado ←/→ y vuelta al principio al llegar al extremo. A la
izquierda de la hora de la clase, plazas ocupadas/totales («2/18
plazas», también en clases finalizadas como dato histórico). El visor
de foto ampliada con nombre quedó validado en real por Iván antes de
esta beta. Pendiente validar las flechas y las plazas antes de la
estable 0.2.0.

## 0.2.0-beta.1 (2026-12-29)

Beta: al pulsar la foto de un apuntado en la tarjeta se amplía y
muestra su nombre; se cierra pulsando fuera, en la ✕ o con Escape, sin
afectar al toque en huecos libres para reservar. README solo en inglés
con la instalación paso a paso como repositorio personalizado y cómo
quedará cuando entre en el catálogo por defecto del Marketplace.
Pendiente de validar en real por Iván antes de la estable 0.2.0 y de
enviar la PR al catálogo.

## 0.1.1 (2026-12-28)

Marketplace metadata fix, no functional changes: `hacs.json` now
declares the minimum Home Assistant version (2026.11.0) and hides the
default branch so published releases are offered instead of commits.

Corrección de metadatos del Marketplace, sin cambios funcionales:
`hacs.json` declara ahora la versión mínima de Home Assistant
(2026.11.0) y oculta la rama por defecto para que se ofrezcan las
versiones publicadas y no los commits.

## 0.1.0 (2026-12-28)

First stable release. Same code as 0.1.0-beta.9, which was validated
against a real account: sign-in with the remembered-device session
persisted across restarts, week agenda, card with day and hour tabs,
manual booking, cancelling and moving to another hour the same day,
gym name and plan line in the header. Automatic booking, the Sunday
opening and the waiting list are implemented but not yet validated
against a real Sunday opening.

Primera versión estable. Mismo código que la 0.1.0-beta.9, validada
contra una cuenta real: acceso con la sesión de dispositivo recordado
guardada entre reinicios, agenda de la semana, tarjeta con pestañas de
día y hora, reserva manual, borrado y cambio a otra hora el mismo día,
nombre del gimnasio y línea de plan en la cabecera. La reserva
automática, la apertura del domingo y la lista de espera están
implementadas pero aún no validadas contra una apertura real de
domingo.

## 0.1.0-beta.9 (2026-12-28)

Day and hour tabs wrap onto several rows instead of scrolling
sideways, and tapping an hour after picking another day no longer
jumps back to today. Moving a booking to another hour the same day
refreshes the agenda first, verifies the new booking landed in a
reloaded agenda before cancelling the previous one, retries a
failed cancellation once after re-checking, and shows WodBuster's
own rejection reason in the card instead of a generic failure, with
safe step-by-step logging. Prepared for the Marketplace default
catalogue: English and Spanish screenshots with fictional data,
README English first and Spanish after with honest limitations.
The plan name does arrive (seen in a real account); a next-payment
date has not been seen yet.

Las pestañas de día y de hora ocupan varias filas en vez de
desplazarse de lado, y tocar una hora tras elegir otro día ya no
devuelve a hoy. Cambiar una reserva a otra hora el mismo día
refresca primero la agenda, comprueba que la reserva nueva ha
entrado en una agenda recargada antes de borrar la anterior,
reintenta una vez una cancelación fallida tras volver a comprobar y
enseña en la tarjeta el motivo de rechazo de WodBuster en vez de un
fallo genérico, con registro seguro paso a paso. Preparado para el
catálogo por defecto del Marketplace: capturas en inglés y español
con datos ficticios, README primero en inglés y después en español
con limitaciones honestas. El nombre del plan sí llega (visto en una
cuenta real); la fecha de próximo pago aún no se ha visto.

## 0.1.0-beta.8 (2026-12-28)

The card no longer stacks every hour of the day: day tabs plus hour
tabs, showing one hour at a time. It opens on the hour you are booked
into that day, else the next class today, else your
automatic-booking hour; an hour picked by hand stays picked across
refreshes. Booking another hour the same day moves your booking —
the new class is booked first and the previous one cancelled only
after, so a failure never leaves you without a booking; a full class
offers the waiting list while keeping your existing booking, and the
card says what was moved. The header shows your gym's name (from the
box page) instead of a generic WodBuster title, unless you set your
own title, plus a plan line with the credits left and plan expiry
when WodBuster returns them. Master_MisServicios carries no plan name
or next-payment date in its known body, so those are only shown if a
gym's reply actually includes them.

La tarjeta ya no apila todas las horas del día: pestañas de día y de
hora, enseñando una hora cada vez. Abre en la hora en la que estás
apuntado ese día, si no en la próxima clase de hoy, si no en tu hora
de reserva automática; una hora elegida a mano se queda elegida entre
refrescos. Apuntarte a otra hora el mismo día mueve tu reserva:
primero se reserva la clase nueva y solo después se borra la
anterior, así un fallo nunca te deja sin reserva; una clase llena
ofrece la lista de espera manteniendo tu reserva actual, y la tarjeta
dice qué se ha cambiado. La cabecera enseña el nombre de tu gimnasio
(de la página del centro) en vez de un título genérico WodBuster,
salvo que pongas tu propio título, y una línea de plan con los
créditos que te quedan y la caducidad cuando WodBuster los devuelve.
Master_MisServicios no lleva nombre de plan ni fecha de próximo pago
en su respuesta conocida, así que solo se enseñan si la respuesta de
un gimnasio los incluye de verdad.

## 0.1.0-beta.7 (2026-12-28)

Restarting Home Assistant no longer signs in again. The
remembered-device session (cookie and member token) is persisted in
Home Assistant's private storage, per config entry, and reused on
startup and polling; a full password login only happens when there
is no saved session or WodBuster rejects it, and a rotated cookie is
saved too. That fresh login on every restart is what made WodBuster
email "Nuevo inicio de sesión en tu cuenta". The password stays only
in the config entry, and removing the entry deletes the saved
session. One last sign-in email can still arrive on the first start
after updating, while the session is saved for the first time.
Includes beta.6: the card opens on today, not Monday.

Reiniciar Home Assistant ya no inicia sesión de nuevo. La sesión de
dispositivo recordado (cookie y token de socio) se guarda en el
almacenamiento privado de Home Assistant, por entrada, y se
reutiliza al arrancar y en los sondeos; solo se entra con la
contraseña cuando no hay sesión guardada o WodBuster la rechaza, y
una cookie rotada también se guarda. Ese inicio nuevo en cada
reinicio era lo que hacía que WodBuster mandara el correo «Nuevo
inicio de sesión en tu cuenta». La contraseña se queda solo en la
entrada de configuración, y borrar la entrada borra la sesión
guardada. Puede llegar un último correo en el primer arranque tras
actualizar, mientras la sesión se guarda por primera vez. Incluye la
beta.6: la tarjeta abre en el día de hoy, no el lunes.

## 0.1.0-beta.6 (2026-12-28)

The card opens on today, not Monday. Without a hand-picked day it now
follows today on every render, so a dashboard left open overnight, or
one that first rendered with only part of the week loaded, no longer
stays stuck on Monday. On Sunday afternoon, with next week already
visible, it still opens on Sunday. If today is not in the agenda
shown, it opens on the first future day with published classes, then
the first future day. A day picked by hand stays picked across
refreshes.

La tarjeta abre en el día de hoy, no el lunes. Sin un día elegido a
mano ahora sigue a hoy en cada refresco, así que un panel abierto
toda la noche, o uno que cargó primero solo parte de la semana, ya no
se queda en el lunes. El domingo por la tarde, con la semana
siguiente ya visible, sigue abriendo en el domingo. Si hoy no está en
la agenda mostrada, abre en el primer día futuro con clases
publicadas y, si no, en el primer día futuro. Un día elegido a mano
se queda elegido entre refrescos.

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
