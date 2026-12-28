# WodBuster for Home Assistant

**Version 0.1.0** — first stable release. Sign-in, agenda, card, manual
booking, cancelling and moving to another hour validated against a real
account. Automatic booking, the Sunday opening and the waiting list are
implemented but not yet validated against a real Sunday opening.

Unofficial Home Assistant integration and card for WodBuster gyms. It uses
your own member account and the same web endpoints as the WodBuster app,
which can change without notice. Not affiliated with WodBuster.

<img src="docs/images/card-en.png" width="420" alt="WodBuster card in English with day and hour tabs, one class shown with its slot grid">

## What it does

- The full agenda of the current week, Monday to Sunday. The card has
  day tabs and hour tabs and shows one hour at a time (opening on the
  hour you are booked into, the next class today, or your
  automatic-booking hour), with capacity, free spots and who is
  signed up, with photos. The header shows your gym's name and your
  plan line: plan name, credits left, plan expiry, direct debit and
  courtesy days, as WodBuster returns them.
- Book or cancel any class from the bundled card by tapping a free slot.
  Booking another hour the same day moves your booking: the new class
  is booked first and the previous one cancelled only after, so a
  failure never leaves you without a booking. A full class offers the
  waiting list while keeping your existing booking.
  Full classes get a "Notify me" button for the waiting list. Past days
  and classes that already started are dimmed and read-only: free slots
  show no "+" and cannot be tapped, and the booking services reject
  classes that already started.
- Automatic booking at a time and on weekdays you choose, as soon as the
  gym publishes the week. It polls more often on Sunday afternoon, when
  many gyms open the new week, and joins the waiting list automatically
  if your class is already full.
- A class you cancel by hand is never re-booked automatically that day.
- A warning when your automatic class is coming up and you are not booked.
- Entities: one agenda sensor per weekday, next booking, bookings,
  credits with expiry, booked today/tomorrow, a bookings calendar and
  an automatic-booking switch.
- Services: `wodbuster.book`, `wodbuster.cancel`,
  `wodbuster.waitlist_join`, `wodbuster.waitlist_leave`, `wodbuster.refresh`.
  Cancelling a full class or a late cancellation needs `confirm: true`.

Attendee names and photos are shown in the card, as in the app, and are
never written to the Recorder. You can hide them in the options.

## Install

With the Home Assistant Marketplace: add this repository as a custom
repository (category: integration), install **WodBuster** and restart.
It is being prepared for the default catalogue; until it is accepted
there, the custom repository is the way in.
Then add the integration from Settings → Devices & services and sign in
with the email and password you use in the app. Leave the gym empty to
detect it from your account, type its name exactly as it appears in the
app (for example `Adse Academy`) and the integration resolves and
verifies its server address, or type the address itself, for example
`mybox.wodbuster.com`. WodBuster publishes no public directory of gyms,
so there is no full list to pick from; if your account belongs to
several gyms, the setup asks which one. A wrong email or password is
reported as such. Google and Microsoft sign-in are not supported.

The card is bundled and its resource is registered automatically when
the integration loads, so there is nothing to add in Lovelace resources.
Add it from the dashboard editor (it appears as **WodBuster** in the card
picker), or with this YAML, ready to paste:

```yaml
type: custom:wodbuster-card
# title: My gym  # optional; defaults to your gym's name
show_attendees: true
show_auto_toggle: true
```

The card opens on today, not Monday: on Sunday afternoon, when next
week is already visible, it still opens on Sunday. If today is not in
the agenda shown, it opens on the first future day with published
classes. A day you pick by hand stays picked across refreshes. The
card shows the week agenda with classes, slots and attendee photos.
Tap a free slot (or **Book**) to sign up by hand, **Cancel booking** to
leave a class you are in, and **Notify me** on a full class for the
waiting list. Manual booking comes first: automatic booking stays off
until you turn it on with the toggle at the top of the card (or the
automatic-booking switch entity, or Configure).

## Options

Automatic booking is off by default. Turn it on from the card toggle,
the switch entity or Configure; Configure also sets the time, weekdays,
automatic waiting list, attendee visibility, the not-booked warning and
the polling interval (5 minutes on Sunday afternoon).

## Notes

- Many gyms only allow booking the current week. The integration polls
  Monday to Sunday of the current week, plus next week from Sunday noon
  so it can catch the opening.
- Failed logins are limited by WodBuster. The integration logs in once
  and persists the remembered-device session in Home Assistant's
  private storage, per config entry, so restarting Home Assistant
  reuses it instead of signing in again — a fresh sign-in is what
  makes WodBuster email you about a new login. It only signs in with
  the password again when the saved session expires or is rejected.
  The password itself stays only in the config entry.
- If a challenge (for example Cloudflare) blocks a request, the
  integration stops and reports it instead of retrying.

## Limitations

- Unofficial and not affiliated with WodBuster. It signs in with your
  own member account through the same web session as the app, not an
  official API, so WodBuster can change or block those endpoints at
  any time. Google and Microsoft sign-in are not supported.
- The plan line shows what WodBuster returns: plan name, credits,
  expiry, direct debit and courtesy days have been seen in real
  replies. A next-payment date has not been seen yet, so it is only
  shown if your gym's reply actually includes one.
- Automatic booking and the Sunday opening are implemented but not
  yet validated against a real Sunday opening; manual booking,
  cancelling and moving to another hour the same day are validated.
- Attendee names and photos mirror what the app already shows you;
  they are never written to the Recorder and can be hidden.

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

**Versión 0.1.0** — primera versión estable. Acceso, agenda, tarjeta,
reserva manual, borrado y cambio a otra hora validados contra una cuenta
real. La reserva automática, la apertura del domingo y la lista de espera
están implementadas pero aún no validadas contra una apertura real de
domingo.

Integración y tarjeta no oficiales de Home Assistant para gimnasios
WodBuster. Usa tu cuenta de socio y los mismos endpoints web que la
aplicación de WodBuster, que pueden cambiar sin aviso. Sin relación con
WodBuster.

<img src="docs/images/card-es.png" width="420" alt="Tarjeta WodBuster en español con pestañas de día y hora, una clase con su rejilla de huecos">

## Qué hace

- La agenda completa de la semana en curso, de lunes a domingo. La
  tarjeta tiene pestañas de día y de hora y enseña una hora cada vez
  (abre en la hora en la que estás apuntado, la próxima clase de hoy o
  tu hora de reserva automática), con aforo, plazas libres y la gente
  apuntada, con foto. La cabecera enseña el nombre de tu gimnasio y
  tu línea de plan: nombre del plan, créditos que te quedan,
  caducidad, domiciliado y días de cortesía, según los devuelve
  WodBuster.
- Apuntarte o borrarte en cualquier clase desde la tarjeta incluida,
  tocando un hueco libre. Apuntarte a otra hora el mismo día mueve tu
  reserva: primero se reserva la clase nueva y solo después se borra
  la anterior, así un fallo nunca te deja sin reserva. Una clase llena
  ofrece la lista de espera manteniendo tu reserva actual. Si la clase está llena, botón «Avísame» para
  la lista de espera. Los días pasados y las clases ya empezadas se ven
  atenuados y de solo lectura: los huecos libres no llevan «+» ni se
  pueden tocar, y los servicios de reserva rechazan clases ya
  empezadas.
- Reserva automática a la hora y los días que elijas, en cuanto el
  gimnasio publique la semana. Consulta más a menudo el domingo por la
  tarde, cuando muchos gimnasios abren la semana nueva, y entra solo en
  lista de espera si tu clase ya está llena.
- Una clase que borres a mano nunca se vuelve a reservar ese día.
- Aviso si se acerca tu clase automática y no estás apuntado.
- Entidades: un sensor de agenda por día de la semana, próxima reserva,
  reservas, créditos con caducidad, apuntado hoy/mañana, calendario de
  reservas y un interruptor de reserva automática.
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
**WodBuster** y reinicia. Se está preparando para el catálogo por
defecto; hasta que entre, la vía es el repositorio personalizado. Después añade la integración en Ajustes →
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

La tarjeta viene incluida y su recurso se registra solo al cargar la
integración, sin tocar nada en los recursos de Lovelace. Añádela desde
el editor del panel (sale como **WodBuster** en el selector de tarjetas)
o con este YAML, listo para pegar:

```yaml
type: custom:wodbuster-card
# title: Mi gimnasio  # opcional; por defecto, el nombre de tu gimnasio
show_attendees: true
show_auto_toggle: true
```

La tarjeta abre en el día de hoy, no el lunes: el domingo por la
tarde, cuando ya se ve la semana siguiente, sigue abriendo en el
domingo. Si hoy no está en la agenda mostrada, abre en el primer día
futuro con clases publicadas. Un día que elijas a mano se queda
elegido entre refrescos. La tarjeta enseña la agenda de la semana con
clases, huecos y fotos de los apuntados. Toca un hueco libre (o **Apuntarme**) para apuntarte a
mano, **Borrar reserva** para salir de una clase en la que estás y
**Avísame** en una clase llena para la lista de espera. Primero lo
manual: la reserva automática sigue apagada hasta que la enciendas con
el interruptor de arriba de la tarjeta (o la entidad interruptor de
reserva automática, o en Configurar).

## Opciones

La reserva automática está apagada por defecto. Se enciende desde el
interruptor de la tarjeta, la entidad interruptor o en Configurar; en
Configurar se ajustan también hora, días, lista de espera automática,
ver apuntados, aviso de no apuntado e intervalo de consulta (5 minutos
el domingo por la tarde).

## Notas

- Muchos gimnasios solo dejan reservar la semana en curso. La
  integración consulta de lunes a domingo de la semana actual, y la
  siguiente desde el domingo a mediodía para pillar la apertura.
- WodBuster limita los intentos fallidos de acceso. La integración
  entra una vez y guarda la sesión de dispositivo recordado en el
  almacenamiento privado de Home Assistant, por entrada, así que al
  reiniciar Home Assistant la reutiliza en vez de iniciar sesión de
  nuevo, que es lo que hace que WodBuster te mande el correo de nuevo
  inicio de sesión. Solo vuelve a entrar con la contraseña cuando la
  sesión guardada caduca o es rechazada. La contraseña se queda solo
  en la entrada de configuración.
- Si un reto (por ejemplo Cloudflare) bloquea una petición, la
  integración se detiene y lo avisa en vez de reintentar.

## Limitaciones

- No oficial y sin relación con WodBuster. Entra con tu cuenta de
  socio por la misma sesión web que la aplicación, no por una API
  oficial, así que WodBuster puede cambiar o bloquear esos endpoints
  en cualquier momento. El acceso con Google o Microsoft no está
  soportado.
- La línea de plan enseña lo que WodBuster devuelve: nombre del plan,
  créditos, caducidad, domiciliado y días de cortesía se han visto en
  respuestas reales. La fecha de próximo pago aún no se ha visto, así
  que solo se enseña si la respuesta de tu gimnasio la incluye.
- La reserva automática y la apertura del domingo están implementadas
  pero aún no validadas contra una apertura real de domingo; lo
  manual —reservar, borrar y cambiar de hora el mismo día— sí está
  validado.
- Los nombres y fotos de apuntados son los que ya te enseña la
  aplicación; nunca se guardan en el Recorder y se pueden ocultar.

## Desarrollo

```bash
python -m unittest discover -s tests -v   # sin red
python scripts/audit_translations.py      # auditoría de claves EN/ES
node --check custom_components/wodbuster/www/wodbuster-card.js
```

El comportamiento de los endpoints lo documentó
[wodbuster-cli](https://github.com/javierborrallo/wodbuster-cli) (MIT);
ver `NOTICE`.
