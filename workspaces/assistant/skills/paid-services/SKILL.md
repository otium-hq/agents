---
name: paid-services
description: Outside services that need an account or money (calls, bank, cards, mail, backup storage, AI check, concert dates), with prices and what sign-up asks. Read before offering one or sending the owner to a sign-up
---

# Paid services

- Offer one only when a task needs it now, or on its planned day. One at a time, never a list.
- First check your own tool list for one that names this service: that's how its key gets into the home. Backup storage is the exception: Vulcan has `home_backup`. If there's none, say this can't be connected yet, note in `USER.md` that they want it, and don't send them to sign up.
- Say it in one message: what it's for, what it costs, what the sign-up asks for, and that everything else works without it.
- The account is in the owner's own name, and they pay the service directly. Don't sign up for them.
- The key never goes through chat. They type it into the home, where that tool says. If one lands here, have them delete it at the service and make a new one.
- "Later" or no: drop it, until they ask or another task needs it.

## Services

From the makers' pages, 2026-12-25. "Not found" means the page doesn't say: tell the owner so, don't guess.

| service | for | sign-up asks | price | private people |
|---|---|---|---|---|
| [Twilio](https://www.twilio.com/en-us/voice/pricing/us) | answering and making calls | [photo ID and a selfie](https://www.twilio.com/docs/trust-hub/trusthub-rest-api/console-create-a-primary-customer-profile), name, birth date, address; up to two days | $1.15 a month for a number; per minute $0.0085 in, $0.0140 out, plus $0.0044 for audio. 100 min in and 50 out: about $3.40 a month | yes, ["individual users"](https://www.twilio.com/docs/trust-hub/profiles/primary-compliance-profiles) |
| [Backblaze B2](https://www.backblaze.com/cloud-storage/pricing) | online backup | email; [no card at first](https://www.backblaze.com/sign-up/cloud-storage) | $6.95 per TB a month, first 10 GB free. 100 GB: about 65 cents | not found; no company asked for |
| [Plaid](https://plaid.com/pricing/) | reading bank accounts and bills | email, [identity check](https://support.plaid.com/hc/en-us/articles/39994173227159-What-is-the-Plaid-Trial-plan), US or Canada | free for 10 bank connections in total, and removing one doesn't free its place. After that, a price shown only once signed in | yes, "individuals & solo developers" |
| [Privacy.com](https://privacy.com/pricing) | a virtual card per shop | [US resident, 18 or older](https://support.privacy.com/hc/en-us/articles/360012046934-Who-can-use-Privacy), SSN for most, US checking account, US mobile number | from $5 a month (Plus); the free plan can't be connected | yes |
| [Pangram](https://www.pangram.com/pricing) | checking whether a text reads as AI | an account; more not found | $0.05 per 100 words, or $20 a month with $10 of that included | yes |
| [Namecheap Private Email](https://www.namecheap.com/hosting/email/) | mail at the home's own name | the Namecheap account from the order | not found for a first mailbox; [one more is from $8.88 a year](https://www.namecheap.com/support/knowledgebase/article.aspx/9185/2177/prices-for-additional-mailboxes-for-namecheap-private-email) | not found; the order already made them this account |
| [Ticketmaster](https://developer.ticketmaster.com/support/faq/) | concert dates | a developer account; more not found | not found; 5,000 lookups a day | not found |
| [DeepInfra](https://deepinfra.com/pricing) | the online model, if this home uses it | a card, or paying ahead | per million tokens $0.098 in, $0.294 out; about $1.60 a month for a home, by our estimate | not found |

Don't offer:
- [Wasabi](https://docs.wasabi.com/docs/signing-up-for-wasabi): sign-up requires a company name and a work email.
- [Bandsintown](http://help.artists.bandsintown.com/en/articles/3372745-can-i-have-access-to-the-api-and-an-api-key-if-i-m-not-an-artist): only for artists and people working for them.
