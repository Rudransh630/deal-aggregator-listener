import os
import re
import asyncio
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from dotenv import load_dotenv
from telethon import TelegramClient, events
from supabase import create_client, Client

load_dotenv()

API_ID = os.getenv('TELEGRAM_API_ID')
API_HASH = os.getenv('TELEGRAM_API_HASH')
PHONE_NUMBER = os.getenv('TELEGRAM_PHONE_NUMBER')
CHANNELS = os.getenv('CHANNELS_TO_LISTEN', '').split(',')
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')
AMAZON_TAG = os.getenv('AMAZON_AFFILIATE_TAG')
FLIPKART_TAG = os.getenv('FLIPKART_AFFILIATE_TAG')

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
client = TelegramClient('session_name', API_ID, API_HASH)

def modify_affiliate_link(url, platform):
    parsed_url = urlparse(url)
    query_params = parse_qs(parsed_url.query)
    
    if platform == 'Amazon' and AMAZON_TAG:
        query_params['tag'] = [AMAZON_TAG]
    elif platform == 'Flipkart' and FLIPKART_TAG:
        query_params['affid'] = [FLIPKART_TAG]
        
    # Reconstruct URL
    new_query = urlencode(query_params, doseq=True)
    new_url = urlunparse((
        parsed_url.scheme,
        parsed_url.netloc,
        parsed_url.path,
        parsed_url.params,
        new_query,
        parsed_url.fragment
    ))
    return new_url

def parse_message(text):
    # Basic regex parsing based on the example format
    # "🔥 LOOT! 🔥 Apple iPhone 15 (128GB) is now just ₹65,999! (MRP ₹79,900) 😱 Link: https://amzn.to/abcdefg. Get extra 5% off with HDFC Bank Card."
    
    deal = {
        'product_name': 'Unknown Product',
        'deal_price': None,
        'original_price': None,
        'link': None,
        'card_offer': None,
        'platform': 'Unknown',
        'category': 'uncategorized'
    }
    
    # Extract Link
    link_match = re.search(r'(https?://[^\s]+)', text)
    if link_match:
        deal['link'] = link_match.group(1).rstrip('.')
        if 'amzn.to' in deal['link'] or 'amazon' in deal['link'].lower():
            deal['platform'] = 'Amazon'
        elif 'flipkart' in deal['link'].lower() or 'fkrt.it' in deal['link'].lower():
            deal['platform'] = 'Flipkart'
            
    # Extract Prices
    prices = re.findall(r'₹([\d,]+)', text)
    if len(prices) >= 1:
        deal['deal_price'] = float(prices[0].replace(',', ''))
    if len(prices) >= 2:
        deal['original_price'] = float(prices[1].replace(',', ''))
        
    # Extract Product Name (heuristic: text before "is now just" or similar)
    name_match = re.search(r'(?:🔥.*?🔥)?\s*(.*?)\s+is now just', text, re.IGNORECASE)
    if name_match:
        deal['product_name'] = name_match.group(1).strip()
        
    # Extract Card Offer
    offer_match = re.search(r'(Get extra.*?Card)', text, re.IGNORECASE)
    if offer_match:
        deal['card_offer'] = offer_match.group(1).strip()
        
    if deal['link']:
        deal['link'] = modify_affiliate_link(deal['link'], deal['platform'])
        
    return deal

@client.on(events.NewMessage(chats=CHANNELS))
async def handler(event):
    text = event.raw_text
    deal_data = parse_message(text)
    
    if deal_data['link']:
        try:
            data, count = supabase.table('deals').insert(deal_data).execute()
            print(f"Inserted deal: {deal_data['product_name']}")
        except Exception as e:
            print(f"Error inserting to DB: {e}")

async def main():
    await client.start(phone=PHONE_NUMBER)
    print("Listening for deals...")
    await client.run_until_disconnected()

if __name__ == '__main__':
    asyncio.run(main())
