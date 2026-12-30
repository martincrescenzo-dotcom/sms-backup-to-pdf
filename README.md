# sms-backup-to-pdf

Turn an Android **SMS Backup & Restore** XML file into clean, printable HTML, then save it as PDF from your browser. Offline, no upload, one Python file, no dependencies.

It reads SMS, MMS photos and group messages. It fixes the emoji codes (`&#55357;&#56832;`) that make normal XML parsers fail on these files. Drafts and failed messages are marked, not shown as sent.

## Usage

1. On the phone, make a message backup with SMS Backup & Restore. You get a file such as `sms-20240301.xml`.
2. List the conversations, then export one:

```bash
python3 sms_to_html.py sms-20240301.xml --list
python3 sms_to_html.py sms-20240301.xml --with 612345678 > chat.html
```

3. Open `chat.html` in a browser and use *Print > Save as PDF*.

`--with` takes part of a name or number, as shown by `--list`. Without it, you get all conversations. Times use your computer's time zone. Call logs are not supported.

Numbers that share their last 9 digits (`+33612345678` and `0612345678`) are treated as one person.

## No Python? Use the browser version

**[Android text messages to PDF](https://martincrescenzo-dotcom.github.io/chatexhibit/android-sms-backup-to-pdf/)** opens the same XML file in your browser. Nothing is uploaded. A readable PDF is free.

If you need the texts for a court, HR or landlord file, the same page can make a numbered exhibit: cover sheet, a number on each message, visible gaps, and the SHA-256 of the backup file and of each photo. That costs €9 once. It is not a certification of authenticity. Ask your lawyer what format they need.

See also: [slack-export-to-pdf](https://github.com/martincrescenzo-dotcom/slack-export-to-pdf), [instagram-chat-to-pdf](https://github.com/martincrescenzo-dotcom/instagram-chat-to-pdf) (Instagram and Messenger), [whatsapp-chat-to-pdf](https://github.com/martincrescenzo-dotcom/whatsapp-chat-to-pdf), [telegram-chat-to-pdf](https://github.com/martincrescenzo-dotcom/telegram-chat-to-pdf), [discord-chat-to-pdf](https://github.com/martincrescenzo-dotcom/discord-chat-to-pdf), [line-chat-to-pdf](https://github.com/martincrescenzo-dotcom/line-chat-to-pdf).

Not affiliated with SyncTech, the maker of SMS Backup & Restore. I maintain both this script and ChatExhibit.

## License

MIT
