"""Every message text the bot sends, in one place (makes Hindi easy in phase 2).

Use say("key", name=value) to fill in the {placeholders}.
"""

REPLIES_EN = {
    # Onboarding (website-first)
    "register_first": "Namaste! Please register on Ruchi-Setu first: {link}\n"
    "Use this same phone number, then message me again.",
    "welcome": "Namaste! I'm Ruchi-Setu. First, please send a photo of your FSSAI certificate.",
    "ask_turnover": "Roughly how much do you sell in a year? (e.g. 5 lakh)",
    "fssai_ok": "FSSAI verified ✓ Now tell me about your first product: ingredients, pack sizes, "
    "MRP and shelf life.",
    "fssai_verified": "FSSAI verified ✓ Number {number}, valid till {until}. "
    "Your labels can now carry this number.",
    "fssai_problems": "I read your certificate, but it needs attention:\n{missing}\n{guidance}",
    "cert_unreadable": "I couldn't read the 14-digit FSSAI number clearly. "
    "Please send a sharper photo of the full certificate, in good light.",
    "not_a_certificate": "That doesn't look like an FSSAI certificate. "
    "Please send a photo of your FSSAI registration or licence.",
    "photos_not_ready": "I can't open photos yet. Please upload the certificate on the website.",
    # General
    "help": "I can take orders and new stock.\n"
    '• Forward an order, e.g. "Ramesh 9900000002 wants 24 mango pickle 200g by Friday"\n'
    '• Log stock, e.g. "made 30 mango 200g today"',
    "ai_down": "Sorry, I couldn't read that just now. Please send it again in a minute.",
    "unclear": "I couldn't read {what}. Please send the full message again.",
    "unknown_button": "That button has expired. Please send the order again.",
    # Orders
    "ask_buyer_phone": "What's the buyer's WhatsApp number? You can forward their contact.",
    "bad_phone": "That doesn't look like a phone number. Send 10 digits or forward their contact.",
    "no_mrp": "{product} {pack} has no MRP yet. Please set it on the website first.",
    "above_mrp": "{product} {pack}: ₹{price} is above the MRP ₹{mrp}. Selling above MRP is not "
    "allowed. Please send the order again.",
    "order_summary": "{lines} for {buyer}, {date}. Total {total}?",
    "fssai_blocked": "I can't make labels yet. Your FSSAI needs attention:\n{missing}\n{guidance}",
    "labels_ready": "Labels are ready (oldest jars first). Check them and tap APPROVE.",
    "label_failed": "Stock is reserved, but I couldn't make the labels. The team has been told.",
    "shortfall": "Not enough stock.\n{lines}\nCook: {ingredients}\nReady by {ready}.\n\n"
    'Message for {buyer}:\n"{draft}"',
    "cancelled": "Order cancelled, jars put back. What should I change?",
    "ask_what_to_fix": "Okay, what's wrong? Send the corrected order and I'll make new labels.",
    "approved_seller": "Sent to {buyer} ✓",
    "buyer_note": "Namaste {buyer}! Your order from {seller} is ready.\n{story}",
    "delay_sent": "Delay message sent to {buyer}. I'll make the labels when new stock is logged.",
    "delay_skipped": "Okay, nothing sent. I'll make the labels when new stock is logged.",
    # Stock-in
    "stock_confirm": "New batch: {qty} × {product} {pack}, made {made}, best before {best}?",
    "no_shelf_life": "{product} has no shelf life saved, so I can't make a batch. "
    "Please add it on the website first.",
    "batch_added": "Batch {batch_no} added ✓",
    "short_now_covered": "Good news: order #{order_id} for {buyer} is now covered.",
}

BUTTONS_EN = {
    "YES": "Yes",
    "NO": "No",
    "APPROVE": "Approve",
    "REDO": "Redo",
    "SEND": "Send",
    "SKIP": "Skip",
    "STOCK_OK": "Add batch",
}


def say(key: str, **values: object) -> str:
    """The reply text for `key`, with its {placeholders} filled in."""
    return REPLIES_EN[key].format(**values)


def button_title(action: str) -> str:
    return BUTTONS_EN[action]
