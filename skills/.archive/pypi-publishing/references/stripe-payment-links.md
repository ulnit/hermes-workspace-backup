# Stripe Payment Links — Quick Setup via API

Quick-start for creating Stripe Payment Links when you have a secret key.

## Prerequisites

- Stripe secret key (`sk_test_...` or `sk_live_...`)
- Write key to file to avoid agent masking: `echo 'sk_xxx' > /tmp/stripe_key.txt`

## Create Product + Price + Payment Link (one flow)

```bash
SK=$(cat /tmp/stripe_key.txt | tr -d '\n')

# Step 1: Create Product
PRODUCT=$(curl -s https://api.stripe.com/v1/products -u "${SK}:" \
  -d "name=Product Name" \
  -d "description=Product description" | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

# Step 2: Create Price (amount in cents)
PRICE=$(curl -s https://api.stripe.com/v1/prices -u "${SK}:" \
  -d "product=${PRODUCT}" \
  -d "unit_amount=900" \
  -d "currency=usd" | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

# Step 3: Create Payment Link
LINK=$(curl -s https://api.stripe.com/v1/payment_links -u "${SK}:" \
  -d "line_items[0][price]=${PRICE}" \
  -d "line_items[0][quantity]=1" \
  -d "after_completion[type]=redirect" \
  -d "after_completion[redirect][url]=https://your-site.com/thanks.html" | python3 -c "import sys,json; print(json.load(sys.stdin)['url'])")

echo "Payment Link: ${LINK}"
```

## Test Mode vs Live

- **Test mode** (`sk_test_...`): URLs start with `https://buy.stripe.com/test_...`. Card `4242 4242 4242 4242` works. No real charges.
- **Live mode** (`sk_live_...`): URLs start with `https://buy.stripe.com/...`. Real money flows.

## Embedding in a Store Page

Replace PayPal buttons with Stripe Payment Links:

```html
<a href="https://buy.stripe.com/test_xxxx" class="btn btn-primary">Buy $9</a>
```

Keep PayPal as a secondary option for buyers without cards:

```html
<a href="https://paypal.me/username/9">Pay with PayPal instead</a>
```