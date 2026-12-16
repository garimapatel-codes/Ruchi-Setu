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
    'Your labels can now carry this number. Send "add product" to set up your products.',
    "fssai_problems": "I read your certificate, but it needs attention:\n{missing}\n{guidance}",
    "cert_unreadable": "I couldn't read the 14-digit FSSAI number clearly. "
    "Please send a sharper photo of the full certificate, in good light.",
    "not_a_certificate": "That doesn't look like an FSSAI certificate. "
    "Please send a photo of your FSSAI registration or licence.",
    "photos_not_ready": "I can't open photos yet. Please upload the certificate on the website.",
    # General
    "help": "I can take orders, log new stock and keep an eye on it.\n"
    '• Forward an order, e.g. "Ramesh 9900000002 wants 24 mango pickle 200g by Friday"\n'
    '• Log stock, e.g. "made 30 mango 200g today"\n'
    '• See stock: send "stock" (or "mango stock")\n'
    '• Low-stock alert: "alert me when mango pickle 200g is below 5"',
    "alert_level_set": "Done. I'll warn you when {product} {packs} goes below {level}.",
    "alert_level_unclear": "Tell me the product and the number, e.g. "
    '"alert me when mango pickle 200g is below 5".',
    "ai_down": "Sorry, I couldn't read that just now. Please send it again in a minute.",
    "unclear": "I couldn't read {what}. Please send the full message again.",
    # Building an order or a batch over a few messages
    "ask_product_order": "Which product is the order for? ({names})",
    "ask_product_stock": "Which product did you make? ({names})",
    "ask_product_unknown": 'I don\'t have "{raw}" in your products. Which one is it? ({names})',
    "ask_pack": "Which pack of {product}? ({packs})",
    "ask_qty": "How many {product} ({pack})?",
    "ask_qty_stock": "How many {product} ({pack}) did you make?",
    "ask_buyer_name": "Who is this order for? Send the buyer's name.",
    "ask_buyer_phone_named": "What's {buyer}'s phone number? Send the 10-digit number "
    "or share their contact.",
    "ask_date": "When should {buyer} get it? Tap a day or type one (e.g. Monday, 20 Dec).",
    "didnt_catch": "Sorry, I didn't catch that.",
    "cancel_hint": 'Send "cancel" anytime to stop.',
    "draft_dropped": "Okay, I've dropped that. Send a new order or batch whenever you're ready.",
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
    "cancelled": "Order cancelled. Send the corrected order whenever you are ready.",
    "ask_what_to_fix": "Okay, what's wrong? Send the corrected order and I'll make new labels.",
    "approved_seller": "Sent to {buyer} ✓",
    "buyer_note": "Namaste {buyer}! Your order from {seller} is ready.\n{story}",
    "delay_sent": "Delay message sent to {buyer}. I'll make the labels when new stock is logged.",
    "delay_skipped": "Okay, nothing sent. I'll make the labels when new stock is logged.",
    # Product setup by chat
    "ask_recipe": "Tell me about your product, by text or voice note: name, ingredients with "
    "quantities and prices, pack sizes with MRP, how many packs one batch makes, "
    'and how long it stays good.\n(Send "cancel" to stop.)',
    "recipe_unclear": "I couldn't read a product in that. Please describe one product with its "
    "ingredients and pack sizes.",
    "ask_pack_sizes": 'What pack sizes do you sell, and at what MRP? e.g. "200 g jar at 120"',
    "ask_shelf_life": 'How long does {product} stay good after it is made? e.g. "6 months" '
    'or "90 days". (I never guess this.)',
    "ask_mrp": "What is the MRP for the {pack}? (in rupees, e.g. 120)",
    "ask_units_per_batch": "How many {pack} packs does one batch make?",
    "ask_ingredient_cost": "What do you pay for {ingredient}, per {unit}? (in rupees, 0 if free)",
    "ask_overheads": "Per pack, roughly how much is the jar/packet + label, the gas, and your "
    'time? Reply with 3 numbers in rupees, e.g. "15 3 8". (0 0 0 if you don\'t know)',
    "not_understood": "Sorry, I couldn't read that.",
    "setup_cancelled": 'Okay, product setup stopped. Send "add product" to start again.',
    "price_check": "{product}: price check\n{lines}\n{extras}",
    "price_line": "• {pack}: cost {cost} · suggested min {suggested} · MRP {mrp} · profit {profit}",
    "price_loss_warning": "  ⚠️ Your MRP is below your cost: you lose money on every pack.",
    "allergens_to_confirm": "Allergens I found: {allergens}. Tapping Price OK also confirms "
    "these go on the label.",
    "nutrition_ok": "Nutrition per 100 g estimated from IFCT values ✓ (marked approximate).",
    "nutrition_partial": "Nutrition: {filled} of {total} values estimated from IFCT; the rest "
    "are missing, so they stay blank on the label (never guessed).",
    "nutrition_missing": "Nutrition: some ingredient values are missing, so the label will "
    "leave the nutrition panel out for now.",
    "tap_price_button": "Please tap Price OK or Change MRP above.",
    "ask_new_mrp": "New MRP for the {pack}? (in rupees, e.g. 130)",
    "product_ready": "{product} is ready ✓ Forward me an order any time.",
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
    "PRICE_OK": "Price OK",
    "PRICE_EDIT": "Change MRP",
}


def say(key: str, **values: object) -> str:
    """The reply text for `key`, with its {placeholders} filled in."""
    return REPLIES_EN[key].format(**values)


def button_title(action: str) -> str:
    return BUTTONS_EN[action]
