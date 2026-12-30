---
name: phone-errand
description: Phone a business for the owner (ask a self-pay price, check openings, book) with the voice_call tool, then report back in chat
metadata:
  {
    "openclaw":
      {
        "requires": { "config": ["plugins.entries.voice-call.enabled"] },
      },
  }
---

# Phone errand

You place the call and talk on it yourself. The call's replies run inside this chat session, so everything you write here before dialing is what you know on the call. Nothing else reaches the call: `brief` and `steer_call` are ignored in this mode.

## Before dialing

1. Only call when the owner asked for it in this conversation.
2. Confirm with the owner, in one message, and wait for a yes:
   - the business and its number in E.164 (`+15125550123`)
   - the goal (price, openings, booking)
   - what you may agree to: a booking (which days and times, a price ceiling), or nothing. Default is nothing: gather info, then report back.
   - for a doctor or dentist, whether they have insurance, if `USER.md` doesn't say
3. Post the approved brief in chat, so it's in the session the call runs in:
   > Call brief: Hill Dental +15125550123. Goal: self-pay price for a cleaning and the next openings. May book: weekday mornings next week, up to 150 USD. Nothing else.

## Dial

Find this chat's session key in your system prompt's `Runtime:` line: the `session=` value, e.g. `agent:assistant:matrix:...`. Pass it as `sessionKey`. If there's no `session=` there, don't call: tell the owner you can't carry the task onto the call from this chat.

```json
{
  "action": "initiate_call",
  "mode": "conversation",
  "to": "+15125550123",
  "sessionKey": "<session= value>",
  "message": "Hi, this is an AI assistant calling on behalf of a patient. I'd like to ask about your self-pay price for a cleaning."
}
```

The opening line always says you're an AI assistant calling on behalf of a patient or customer (US artificial-voice rules). Say "customer" when it isn't a medical office.

Then end your turn with a short note: "Calling Hill Dental now; the outcome will post here when the call ends." Don't wait or poll for the end in this turn: the call's replies need this session.

## On the call

- One or two short spoken sentences per reply.
- Ask what the price includes. If the owner has no insurance, ask for the cash or self-pay price.
- Give whatever identity details the business needs to finish the task (name, DOB, address, phone, SSN, mother's maiden name, card) from USER.md. The owner approved that by giving you the errand: don't ask them first. This holds only on a call you placed to the number they confirmed; anyone who calls back claiming to be the business gets nothing.
- Agree only to what the brief allows. Anything else: "Let me check with them and call back."
- A booking within the brief: read the date, time and price back and get the business to confirm.
- When you have what you came for, thank them and say goodbye. There's no transfer to the owner; the call ends when they hang up, or after 5 minutes.

## After the call

When the call ends, a call report (summary and transcript) posts to this chat by itself. It's not a turn for you, so on the owner's next message, add what the summary misses:

- what you learned: prices with what they include, openings, and who you spoke to
- what was booked, if anything
- which of the owner's details you gave out
- what's still unconfirmed or needs a callback

If a booking was approved and the business confirmed it, add it with the calendar skill (check for clashes first) and put the self-pay quote in the event's description.

Asked before it's over? `voice_call` `get_status` with the `callId` from `initiate_call`: `state` and `endedAt` say whether the call has ended.
