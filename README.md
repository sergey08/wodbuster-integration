# WodBuster for Home Assistant

**Version 0.1.0-beta.2** — public beta, not yet validated against a real account.

Unofficial Home Assistant integration and card for WodBuster gyms. It uses
your own member account and the same web endpoints as the WodBuster app,
which can change without notice. Not affiliated with WodBuster.

## What it does

- The full agenda of the current week, Monday to Sunday, class by class:
  time, activity, capacity, free spots and who is signed up, with photos.
- Book or cancel any class from the bundled card by tapping a free slot.
  Full classes get a "Notify me" button for the waiting list.
- Automatic booking at a time and on weekdays you choose, as soon as the
  gym publishes the week. It polls more often on Sunday afternoon, when
  many gyms open the new week, and joins the waiting list automatically
  if your class is already full.
- A class you cancel by hand is never re-booked automatically that day.
- A warning when your automatic class is coming up and you are not booked.
- Entities: one agenda sensor per weekday, next booking, bookings,
  credits with expiry, booked today/tomorrow and a bookings calendar.
- Services: `wodbuster.book`, `wodbuster.cancel`,
  `wodbuster.waitlist_join`, `wodbuster.waitlist_leave`, `wodbuster.refresh`.
  Cancelling a full class or a late cancellation needs `confirm: true`.

Attendee names and photos are shown in the card, as in the app, and are
never written to the Recorder. You can hide them in the options.

## Install

With the Home Assistant Marketplace: add this repository as a custom
repository (category: integration), install **WodBuster** and restart.
Then add the integration from Settings → Devices & services and sign in
with the email and password you use in the app. Leave the gym empty to
detect it from your account, type its name exactly as it appears in the
app (for example `Adse Academy`) and the integration resolves and
verifies its server address, or type the address itself, for example
`mybox.wodbuster.com`. WodBuster publishes no public directory of gyms,
so there is no full list to pick from; if your account belongs to
several gyms, the setup asks which one. A wrong email or password is
reported as such. Google and Microsoft sign-in are not supported.

The card is bundled and registered automatically. Add it with:

```yaml
type: custom:wodbuster-card
```

## Options

Automatic booking is off until you turn it on in Configure: time,
weekdays, automatic waiting list, attendee visibility, the not-booked
warning and the polling interval (5 minutes on Sunday afternoon).

## Notes

- Many gyms only allow booking the current week. The integration polls
  Monday to Sunday of the current week, plus next week from Sunday noon
  so it can catch the opening.
- Failed logins are limited by WodBuster. The integration logs in once,
  keeps the session cookie and only logs in again when it expires.
- If a challenge (for example Cloudflare) blocks a request, the
  integration stops and reports it instead of retrying.

## Development

```bash
python -m unittest discover -s tests -v   # offline, no network
python scripts/audit_translations.py      # EN/ES key audit
node --check custom_components/wodbuster/www/wodbuster-card.js
```

Endpoint behaviour was documented by
[wodbuster-cli](https://github.com/javierborrallo/wodbuster-cli) (MIT);
see `NOTICE`.

---

# WodBuster para Home Assistant

**Versión 0.1.0-beta.2** — beta pública, aún sin validar contra una cuenta real.

Integración y tarjeta no oficiales de Home Assistant para gimnasios
WodBuster. Usa tu cuenta de socio y los mismos endpoints web que la
aplicación de WodBuster, que pueden cambiar sin aviso. Sin relación con
WodBuster.

## Qué hace

- La agenda completa de la semana en curso, de lunes a domingo, clase a
  clase: hora, actividad, aforo, plazas libres y la gente apuntada, con
  foto.
- Apuntarte o borrarte en cualquier clase desde la tarjeta incluida,
  tocando un hueco libre. Si la clase está llena, botón «Avísame» para
  la lista de espera.
- Reserva automática a la hora y los días que elijas, en cuanto el
  gimnasio publique la semana. Consulta más a menudo el domingo por la
  tarde, cuando muchos gimnasios abren la semana nueva, y entra solo en
  lista de espera si tu clase ya está llena.
- Una clase que borres a mano nunca se vuelve a reservar ese día.
- Aviso si se acerca tu clase automática y no estás apuntado.
- Entidades: un sensor de agenda por día de la semana, próxima reserva,
  reservas, créditos con caducidad, apuntado hoy/mañana y calendario de
  reservas.
- Servicios: `wodbuster.book`, `wodbuster.cancel`,
  `wodbuster.waitlist_join`, `wodbuster.waitlist_leave` y
  `wodbuster.refresh`. Borrar una clase llena o cancelar tarde necesita
  `confirm: true`.

Los nombres y fotos de los apuntados se ven en la tarjeta, como en la
aplicación, y nunca se guardan en el Recorder. Puedes ocultarlos en las
opciones.

## Instalación

Con el Marketplace de Home Assistant: añade este repositorio como
repositorio personalizado (categoría: integración), instala
**WodBuster** y reinicia. Después añade la integración en Ajustes →
Dispositivos y servicios y entra con el correo y la contraseña de la
aplicación. Deja el gimnasio vacío para detectarlo desde tu cuenta,
escribe su nombre tal como aparece en la aplicación (por ejemplo
`Adse Academy`) y la integración resuelve y comprueba la dirección de
su servidor, o escribe la dirección, por ejemplo
`mybox.wodbuster.com`. WodBuster no publica un directorio de gimnasios,
así que no hay una lista completa de la que elegir; si tu cuenta
pertenece a varios gimnasios, la configuración pregunta cuál. Si el
correo o la contraseña son incorrectos, se indica expresamente. El
acceso con Google o Microsoft no está soportado.

La tarjeta viene incluida y se registra sola. Se añade con:

```yaml
type: custom:wodbuster-card
```

## Opciones

La reserva automática está apagada hasta que la actives en Configurar:
hora, días, lista de espera automática, ver apuntados, aviso de no
apuntado e intervalo de consulta (5 minutos el domingo por la tarde).

## Notas

- Muchos gimnasios solo dejan reservar la semana en curso. La
  integración consulta de lunes a domingo de la semana actual, y la
  siguiente desde el domingo a mediodía para pillar la apertura.
- WodBuster limita los intentos fallidos de acceso. La integración
  entra una vez, guarda la cookie de sesión y solo vuelve a entrar
  cuando caduca.
- Si un reto (por ejemplo Cloudflare) bloquea una petición, la
  integración se detiene y lo avisa en vez de reintentar.

## Desarrollo

```bash
python -m unittest discover -s tests -v   # sin red
python scripts/audit_translations.py      # auditoría de claves EN/ES
node --check custom_components/wodbuster/www/wodbuster-card.js
```

El comportamiento de los endpoints lo documentó
[wodbuster-cli](https://github.com/javierborrallo/wodbuster-cli) (MIT);
ver `NOTICE`.
