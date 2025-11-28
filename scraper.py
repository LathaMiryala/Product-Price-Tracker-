import requests
from bs4 import BeautifulSoup
from price_parser import Price
import time
import random
import urllib.parse

USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0',
]

def get_headers():
    """Return random user agent headers"""
    return {
        'User-Agent': random.choice(USER_AGENTS),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }

def search_amazon(query, max_results=20):
    """Search Amazon for products - Get more results"""
    try:
        encoded_query = urllib.parse.quote(query)
        search_url = f"https://www.amazon.in/s?k={encoded_query}"
        
        print(f"\n🔍 Searching Amazon: {search_url}")
        time.sleep(random.uniform(1, 2))
        
        response = requests.get(search_url, headers=get_headers(), timeout=15)
        print(f"📊 Amazon Response Status: {response.status_code}")
        
        if response.status_code != 200:
            print(f"❌ Amazon search failed")
            return []
        
        soup = BeautifulSoup(response.content, 'lxml')
        results = []
        
        # Find all product containers - try multiple selectors
        products = soup.select('div[data-component-type="s-search-result"]')
        
        if not products:
            products = soup.select('div.s-result-item[data-asin]')
        
        if not products:
            products = soup.find_all('div', {'data-asin': True, 'data-index': True})
        
        print(f"📦 Found {len(products)} Amazon products on page")
        
        for idx, product in enumerate(products):
            if len(results) >= max_results:
                break
                
            try:
                # Get ASIN
                asin = product.get('data-asin', '')
                if not asin or len(asin) < 5:
                    continue
                
                # Product name - try all possible selectors
                name_elem = None
                name_selectors = [
                    'h2 a span',
                    'h2 span',
                    'span.a-size-medium',
                    'span.a-size-base-plus',
                    'div.a-section h2 a span'
                ]
                
                for selector in name_selectors:
                    name_elem = product.select_one(selector)
                    if name_elem and name_elem.get_text().strip():
                        break
                
                if not name_elem:
                    print(f"  ⚠️ Product {idx+1}: No name found")
                    continue
                
                name = name_elem.get_text().strip()
                
                # Price - try all possible selectors
                price_elem = None
                price_selectors = [
                    'span.a-price span.a-offscreen',
                    'span.a-price-whole',
                    'span.a-color-price',
                    'span[data-a-color="base"]'
                ]
                
                for selector in price_selectors:
                    price_elem = product.select_one(selector)
                    if price_elem:
                        break
                
                if not price_elem:
                    print(f"  ⚠️ {name[:40]}...: No price found")
                    continue
                
                price_text = price_elem.get_text().strip()
                price = Price.fromstring(price_text)
                
                if not price.amount or float(price.amount) <= 0:
                    print(f"  ⚠️ {name[:40]}...: Invalid price")
                    continue
                
                # Product URL
                link_elem = product.select_one('h2 a') or product.select_one('a.a-link-normal')
                if not link_elem or not link_elem.get('href'):
                    continue
                
                href = link_elem.get('href')
                if href.startswith('/'):
                    product_url = 'https://www.amazon.in' + href
                elif href.startswith('http'):
                    product_url = href
                else:
                    product_url = 'https://www.amazon.in/' + href
                
                # Image
                img_elem = product.select_one('img.s-image') or product.select_one('img')
                image_url = img_elem.get('src') if img_elem else None
                
                results.append({
                    'name': name,
                    'price': float(price.amount),
                    'website': 'Amazon',
                    'url': product_url,
                    'image': image_url
                })
                
                print(f"  ✅ Product {len(results)}: {name[:50]}... - ₹{price.amount}")
                
            except Exception as e:
                print(f"  ❌ Error parsing product {idx+1}: {e}")
                continue
        
        print(f"✅ Successfully scraped {len(results)} products from Amazon\n")
        return results
    
    except Exception as e:
        print(f"❌ Error searching Amazon: {e}\n")
        return []

def search_flipkart(query, max_results=20):
    """Search Flipkart for products - Get more results"""
    try:
        encoded_query = urllib.parse.quote(query)
        search_url = f"https://www.flipkart.com/search?q={encoded_query}"
        
        print(f"🔍 Searching Flipkart: {search_url}")
        time.sleep(random.uniform(1, 2))
        
        response = requests.get(search_url, headers=get_headers(), timeout=15)
        print(f"📊 Flipkart Response Status: {response.status_code}")
        
        if response.status_code != 200:
            print(f"❌ Flipkart search failed")
            return []
        
        soup = BeautifulSoup(response.content, 'lxml')
        results = []
        
        # Try multiple container selectors
        products = soup.select('div._1AtVbE')
        
        if not products:
            products = soup.select('div._13oc-S')
        
        if not products:
            products = soup.select('div[data-id]')
        
        if not products:
            products = soup.select('a.CGtC98')
        
        if not products:
            # Find any div with product-like structure
            products = soup.find_all('div', class_=lambda x: x and ('_1AtVbE' in str(x) or '_13oc-S' in str(x)))
        
        print(f"📦 Found {len(products)} Flipkart products on page")
        
        for idx, product in enumerate(products):
            if len(results) >= max_results:
                break
                
            try:
                # Product name - multiple selectors
                name_elem = None
                name_selectors = [
                    'div._4rR01T',
                    'a.s1Q9rs',
                    'a.IRpwTa',
                    'div.KzDlHZ',
                    'a._2rpwqI',
                    'div._2WkVRV'
                ]
                
                for selector in name_selectors:
                    name_elem = product.select_one(selector)
                    if name_elem and name_elem.get_text().strip():
                        break
                
                if not name_elem:
                    print(f"  ⚠️ Product {idx+1}: No name found")
                    continue
                
                name = name_elem.get_text().strip()
                
                # Price - multiple selectors
                price_elem = None
                price_selectors = [
                    'div._30jeq3',
                    'div._30jeq3._16Jk6d',
                    'div._25b18c',
                    'div.Nx9bqj',
                    'div._3I9_wc'
                ]
                
                for selector in price_selectors:
                    price_elem = product.select_one(selector)
                    if price_elem:
                        break
                
                if not price_elem:
                    print(f"  ⚠️ {name[:40]}...: No price found")
                    continue
                
                price_text = price_elem.get_text().strip()
                price = Price.fromstring(price_text)
                
                if not price.amount or float(price.amount) <= 0:
                    print(f"  ⚠️ {name[:40]}...: Invalid price")
                    continue
                
                # Product URL
                link_elem = None
                link_selectors = [
                    'a._1fQZEK',
                    'a.s1Q9rs',
                    'a.CGtC98',
                    'a._2rpwqI',
                    'a'
                ]
                
                for selector in link_selectors:
                    link_elem = product.select_one(selector)
                    if link_elem and link_elem.get('href'):
                        break
                
                if not link_elem or not link_elem.get('href'):
                    continue
                
                href = link_elem.get('href')
                if href.startswith('/'):
                    product_url = 'https://www.flipkart.com' + href
                elif href.startswith('http'):
                    product_url = href
                else:
                    product_url = 'https://www.flipkart.com/' + href
                
                # Image
                img_elem = product.select_one('img._396cs4') or product.select_one('img._2r_T1I') or product.select_one('img')
                image_url = img_elem.get('src') if img_elem else None
                
                results.append({
                    'name': name,
                    'price': float(price.amount),
                    'website': 'Flipkart',
                    'url': product_url,
                    'image': image_url
                })
                
                print(f"  ✅ Product {len(results)}: {name[:50]}... - ₹{price.amount}")
                
            except Exception as e:
                print(f"  ❌ Error parsing product {idx+1}: {e}")
                continue
        
        print(f"✅ Successfully scraped {len(results)} products from Flipkart\n")
        return results
    
    except Exception as e:
        print(f"❌ Error searching Flipkart: {e}\n")
        return []

def scrape_amazon(url):
    """Scrape product details from Amazon"""
    try:
        time.sleep(random.uniform(1, 2))
        response = requests.get(url, headers=get_headers(), timeout=15)
        
        if response.status_code != 200:
            return None
        
        soup = BeautifulSoup(response.content, 'lxml')
        
        price_selectors = [
            'span.a-price span.a-offscreen',
            'span.a-price-whole',
            'span#priceblock_dealprice',
            'span#priceblock_ourprice',
            'span.a-color-price'
        ]
        
        price_text = None
        for selector in price_selectors:
            price_elem = soup.select_one(selector)
            if price_elem:
                price_text = price_elem.get_text()
                break
        
        if not price_text:
            return None
        
        price = Price.fromstring(price_text)
        
        title = soup.select_one('#productTitle') or soup.select_one('h1.a-size-large')
        name = title.get_text().strip() if title else "Unknown Product"
        
        return {
            'name': name,
            'price': float(price.amount) if price.amount else None,
            'website': 'Amazon'
        }
    except Exception as e:
        print(f"Error scraping Amazon: {e}")
        return None

def scrape_flipkart(url):
    """Scrape product details from Flipkart"""
    try:
        time.sleep(random.uniform(1, 2))
        response = requests.get(url, headers=get_headers(), timeout=15)
        
        if response.status_code != 200:
            return None
        
        soup = BeautifulSoup(response.content, 'lxml')
        
        price_selectors = [
            'div._30jeq3._16Jk6d',
            'div._30jeq3',
            'div._25b18c div._30jeq3',
            'div.Nx9bqj'
        ]
        
        price_text = None
        for selector in price_selectors:
            price_elem = soup.select_one(selector)
            if price_elem:
                price_text = price_elem.get_text()
                break
        
        if not price_text:
            return None
        
        price = Price.fromstring(price_text)
        
        name_elem = soup.select_one('span.B_NuCI') or soup.select_one('h1.yhB1nd')
        name = name_elem.get_text().strip() if name_elem else "Unknown Product"
        
        return {
            'name': name,
            'price': float(price.amount) if price.amount else None,
            'website': 'Flipkart'
        }
    except Exception as e:
        print(f"Error scraping Flipkart: {e}")
        return None

def scrape_product(url):
    """Route scraping to appropriate function based on URL"""
    if 'amazon' in url.lower():
        return scrape_amazon(url)
    elif 'flipkart' in url.lower():
        return scrape_flipkart(url)
    else:
        try:
            time.sleep(random.uniform(1, 2))
            response = requests.get(url, headers=get_headers(), timeout=15)
            soup = BeautifulSoup(response.content, 'lxml')
            
            text = soup.get_text()
            price = Price.fromstring(text)
            
            title = soup.find('title')
            name = title.get_text().strip() if title else "Unknown Product"
            
            return {
                'name': name,
                'price': float(price.amount) if price.amount else None,
                'website': 'Generic'
            }
        except Exception as e:
            print(f"Error with generic scraper: {e}")
            return None
