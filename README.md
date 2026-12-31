# WodBuster for Home Assistant

**Version 0.5.0-beta.1** — prerelease; latest stable 0.4.2. Sign-in, agenda, card, manual booking,
cancelling and moving to another hour validated against a real
account. Tapping an attendee photo shows it enlarged with their
name, with left/right arrows to move between the attendees of the
same class, plus the booked/total spots next to the class time.
Once you are booked that day, every other class that day is a move
to that time ("Move to this time"), whether WodBuster marks it
"Cambiable" or "Inscribible"; with no booking that day the button
is plain "Book". Moving cancels the previous booking first (after
checking the new class still has free spots on a fresh agenda),
books the new class immediately, and re-books the previous one at
once if the new booking fails, reporting the verified state either
way. Automatic booking, the Sunday opening and the waiting list are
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
  signed up, with photos, and the booked/total spots (for example
  2/18) left of the class time. Tap an attendee's photo to see it
  enlarged with their name; the ‹ › arrows (or ←/→ keys) move between
  the attendees of that class, wrapping around at both ends, with a
  counter such as 3/12. Tap outside, the ✕ or Escape closes it. The header
  shows your gym's name and your plan line: plan name, credits left,
  plan expiry, direct debit and
  courtesy days, as WodBuster returns them.
- Book or cancel any class from the bundled card by tapping a free slot.
  Booking another hour the same day moves your booking: WodBuster
  rejects a second booking that day, so the previous booking is
  cancelled first (only after a fresh check that the new class has
  free spots), the new class is booked immediately, and if that
  fails your previous booking is re-booked at once and the real
  verified state is shown. The confirmation explains this order. Classes WodBuster marks
  "Cambiable" (you are booked at another hour that day) show a
  "Move to this time" button and tappable free slots — as does every
  other class that day once you hold a booking, whatever its state. A full class offers the
  waiting list while keeping your existing booking.
  Full classes get a "Notify me" button for the waiting list. If a
  spot frees in a class you are waiting for, the integration books
  it directly at the next agenda check and warns you with a Home
  Assistant notification, firing a `wodbuster_waitlist_booked`
  event (entry, date, time, activity) for automations. If you
  already hold another booking that day it never moves it on its
  own -- which you chose last cannot be known -- so it warns that
  a spot is free (`wodbuster_waitlist_spot_free`) and you decide
  from the card. A rejection warns too
  (`wodbuster_waitlist_failed`) and is not retried in a loop.
  The card says so on the waiting class, leaving the list stays
  manual, and the behaviour can be switched off in the options. Past days
  and classes that already started are dimmed and read-only: free slots
  show no "+" and cannot be tapped, and the booking services reject
  classes that already started.
- Automatic pre-booking in two modes: the same time on the weekdays
  you mark, or a different time per day, marking which days pre-book
  (unmarked days are skipped and keep their time), as
  soon as the gym publishes the week. The Sunday opening is caught
  automatically during Sunday afternoon, or checked at a fixed Sunday
  time you choose, retrying every 5 minutes for two hours and warning
  you if it could not book. It joins the waiting list automatically
  if your class is already full, and the card shows the schedule
  beside the toggle, e.g. "Mon-Fri 14:15 · Sunday: automatic".
  Tap **Configure** beside the toggle to edit the whole schedule
  from the card itself, with the gym's real class hours in the
  dropdowns; it saves to the same options Configure shows.
- A class you cancel by hand is never re-booked automatically that day.
- A warning when your automatic class is coming up and you are not booked.
- Entities: one agenda sensor per weekday, next booking, bookings,
  credits with expiry, booked today/tomorrow, a bookings calendar and
  an automatic-booking switch.
- Services: `wodbuster.book`, `wodbuster.cancel`,
  `wodbuster.waitlist_join`, `wodbuster.waitlist_leave`, `wodbuster.refresh`
  and `wodbuster.set_auto_booking` (the pre-booking schedule, as
  saved from the card).
  Cancelling a full class or a late cancellation needs `confirm: true`.

Attendee names and photos are shown in the card, as in the app, and are
never written to the Recorder. You can hide them in the options.

## Install

WodBuster is in the Marketplace default catalogue, so there is no
custom repository to add:

1. In Home Assistant, open the **Marketplace** (HACS) from the sidebar.
2. Search for **WodBuster**, open it and click **Download**. To try a
   beta instead of the stable release, open the **⋮** menu on its page
   first, enable **Show beta versions**, and pick the beta in the
   version selector when downloading.
3. **Restart Home Assistant** when it asks you to.
4. Go to **Settings → Devices & services → Add integration**, search
   for **WodBuster** and sign in (next paragraph).
5. Add the card to a dashboard (below).

If the search does not find it yet, the catalogue data on your
instance may still be catching up: update the Marketplace data from
its **⋮** menu and search again later.

Sign in with the email and password you use in the app. Leave the gym empty to
detect it from your account, type its name exactly as it appears in the
app (for example `Adse Academy`) and the integration resolves and
verifies its server address, or type the address itself, for example
`mybox.wodbuster.com`. WodBuster publishes no public directory of gyms,
so there is no full list to pick from; if your account belongs to
several gyms, the setup asks which one. A wrong email or password is
reported as such. Google and Microsoft sign-in are not supported.

The card is bundled and its resource is registered automatically when
the integration loads, so there is nothing to add in Lovelace resources.
Add it from the dashboard editor: it appears as **WodBuster** in the
card picker, and everything is set in its visual editor, no YAML to
touch. The editor has four clearly labelled options:

- **Account and gym**: which WodBuster user the card shows. You can
  add the integration several times, once per user and gym, and give
  each person their own card; leave it on Automatic when there is a
  single account. With several accounts and no pick, the card asks
  you to choose instead of mixing agendas.
- **Title**: leave empty to show the gym name.
- **Show attendee photos and names**: off shows only free and taken
  spots.
- **Show automatic booking**: the toggle and Configure panel for
  pre-booking from the card.

The card opens on today, not Monday: on Sunday afternoon, when next
week is already visible, it still opens on Sunday. If today is not in
the agenda shown, it opens on the first future day with published
classes. A day you pick by hand stays picked across refreshes. The
card shows the week agenda with classes, slots and attendee photos.
Tap an attendee's photo to see it enlarged with their name and use
the arrows to move between attendees. Tap a free
slot (or **Book**) to sign up by hand, **Cancel booking** to
leave a class you are in, and **Notify me** on a full class for the
waiting list. Manual booking comes first: automatic booking stays off
until you turn it on with the toggle at the top of the card (or the
automatic-booking switch entity, or Configure).

## Options

Automatic booking is off by default. Turn it on from the card toggle,
the switch entity or Configure. The pre-booking schedule is edited
from the card: tap **Configure** beside the toggle and pick the mode
(same time on marked weekdays, or a time per day with a mark per
day for the days that pre-book; your existing time and weekdays carry over) and the Sunday check
(automatic on Sunday afternoon, or a fixed Sunday time with retries
and a warning if it fails). It saves to the integration options and
applies live, so Configure shows the same values and can also edit
them, together with the automatic waiting list, attendee visibility,
the not-booked warning and the polling interval.

## Phone warning when a waiting-list spot is taken

The integration already warns inside Home Assistant and fires
`wodbuster_waitlist_booked`. To also get it on your phone, create
an automation like this one and replace `notify.mobile_app_your_phone`
with your own phone's notify service (Settings → Devices &
services → your phone, or Developer tools → Actions, searching
`notify.`):

```yaml
alias: "WodBuster: spot taken from the waiting list"
triggers:
  - trigger: event
    event_type: wodbuster_waitlist_booked
actions:
  - action: notify.mobile_app_your_phone
    data:
      title: WodBuster
      message: >-
        Spot taken from the waiting list:
        {{ trigger.event.data.activity }} on
        {{ trigger.event.data.date }} at
        {{ trigger.event.data.time }}. You are booked.
mode: single
```

The same shape works for `wodbuster_waitlist_spot_free` (a spot
freed but you already hold another booking that day, so nothing
was moved) and `wodbuster_waitlist_failed` (WodBuster rejected
the booking).

## Notes

- Many gyms only allow booking the current week. The integration polls
  Monday to Sunday of the current week, plus next week from Sunday noon
  in automatic mode, or from your fixed Sunday time in fixed mode, so
  it can catch the opening.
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
