## MicroNotif


### TODO:
- [x] SMS.
- [ ] Email.
- [ ] Push notification.


### SMS notifiers

Set `SMS_NOTIFIER_CLS` to the notifier class path.

#### Kavenegar

```
SMS_NOTIFIER_CLS=micro_notif.notifiers.sms.kavenegar.KavenegarSMSNotifier
KAVENEGAR_API_KEY=YOUR_SUPER_SECRET_API_KEY
KAVENEGAR_SENDER=SENDER_NUMBER
```

#### Faraz SMS

Official service: [https://farazsms.com](https://farazsms.com)  
API docs: [https://docs.farazsms.com](https://docs.farazsms.com)  
API base URL: `https://api.farazsms.com`

```
SMS_NOTIFIER_CLS=micro_notif.notifiers.sms.farazsms.FarazSMSNotifier
FARAZSMS_API_KEY=YOUR_SUPER_SECRET_API_KEY
FARAZSMS_LINE_NUMBER=LINE_NUMBER
FARAZSMS_NUMBER_FORMAT=english
```

`FarazSMSNotifier.send()` posts a simple SMS to `POST /ws/v1/sms/simple` with headers `Api-Key`, `Content-Type: application/json`, and `Accept: application/json`.

Pattern / OTP messages can be sent with `FarazSMSNotifier.send_pattern()` against `POST /ws/v1/sms/pattern`.
