import re
import json
import requests
import pandas as pd
from bs4 import BeautifulSoup
import argparse
import time
import os

def scrape_futbin(max_pages=None, output_file='data/raw_futbin.csv'):
    # Ensure directory exists
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    fifa = {
        '24': 'EA FC24'
    }

    cardColumns = ['ID', 'Name', 'Rating', 'Price', 'PercentageChange', 'SkillsMoves', 'WeakFoot',
                   'Pace', 'Shooting', 'Passing', 'Dribbling', 'Defending',
                   'Physicality', 'Height', 'Division', 'Inches', 'Popularity', 
                   'BaseStats', 'IngameStats', 'Nothing', 'Position', 'Club',
                   'Country', 'League', 'NationPic', 'ClubPic', 'PlayerPic']
    
    # Initialize CSV
    if os.path.exists(output_file):
        os.remove(output_file)
        
    # Write header
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(','.join(cardColumns) + '\n')

    headers_ua = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}

    for key, value in fifa.items():
        id_counter = 0
        print('Doing ' + value)
        
        # Initial request to get page count
        url = 'https://www.futbin.com/' + key + '/players'
        try:
            FutBin = requests.get(url, headers=headers_ua)
            FutBin.raise_for_status()
        except Exception as e:
            print(f"Error fetching initial page: {e}")
            return

        bs = BeautifulSoup(FutBin.text, 'html.parser')
        
        try:
            # Try finding the last page number
            pagination = bs.findAll('li', {'class': 'page-item'})
            if pagination:
                TotalPages = str(pagination[-2].text).strip() # Usually -2 is the last number, -1 is "Next"
                if not TotalPages.isdigit():
                     TotalPages = str(pagination[-1].text).strip()
            else:
                TotalPages = "1"
        except Exception as e:
            print(f"Could not determine total pages: {e}. Defaulting to 1.")
            TotalPages = "1"

        total_pages_int = int(TotalPages) if TotalPages.isdigit() else 1
        print('Number of pages available: ' + str(total_pages_int))
        
        if max_pages:
            total_pages_int = min(total_pages_int, max_pages)
            print(f"Limiting to {total_pages_int} pages.")

        for page in range(1, total_pages_int + 1):
            print(f"Scraping page {page}...")
            try:
                page_url = 'https://www.futbin.com/' + key + '/players?page=' + str(page)
                FutBin = requests.get(page_url, headers=headers_ua)
                bs = BeautifulSoup(FutBin.text, 'html.parser')
                table = (bs.find('table', {'id': 'repTb'}))
                if not table:
                    print("Table not found on page", page)
                    continue
                    
                tbody = table.find('tbody')
                extracted = tbody.findAll('tr', {'class': re.compile('player_tr_\d+')})
                
                Card = []
                for cardDetails in extracted:
                    # Logic copied and adapted from original script
                    teamLeague = []
                    links = cardDetails.findAll('a', {'href': re.compile('^/24/players\?page=')})
                    for i in links:
                        if 'data-original-title' in i.attrs:
                            teamLeague.append(i['data-original-title'])
                    
                    # Fallback if teamLeague detection fails (sometimes format changes)
                    if len(teamLeague) < 3:
                         # try parsing text?
                         pass

                    player_name_element = cardDetails.find('a', {'class': 'player_name_players_table'})
                    player_full_name = player_name_element.text.strip() if player_name_element else 'N/A'

                    tds = cardDetails.findAll('td')
                    stats_td = tds
                    
                    # The original script relies on fixed indices which is brittle.
                    # We will try to map loosely if possible, but strict adherence to original first.
                    
                    # Skills/WF usually at index 7?
                    try:
                        skills_weak = tds[7].text.strip().split()
                        SkillsMoves = skills_weak[0] if len(skills_weak) > 0 else 'N/A'
                        WeakFoot = skills_weak[1] if len(skills_weak) > 1 else 'N/A'
                    except:
                        SkillsMoves = 'N/A'
                        WeakFoot = 'N/A'
                    
                    # Work rates at 8?
                    # ... simplifying extraction for now to just get stats
                    
                    # Extract typical Stats (PAC, SHO, etc)
                    # Use class identifiers if available
                    # Indices typically:
                    # 9: PAC, 10: SHO, 11: PAS, 12: DRI, 13: DEF, 14: PHY
                    # Re-verify based on table headers usually.
                    
                    try:
                        pace = tds[9].text.strip()
                        sho = tds[10].text.strip()
                        pas = tds[11].text.strip()
                        dri = tds[12].text.strip()
                        def_ = tds[13].text.strip()
                        phy = tds[14].text.strip()
                        rating = tds[1].text.strip()
                        pos = tds[2].text.strip()
                        # Price is often dynamic, ignore for now
                    except IndexError:
                        continue

                    # Revision / Version
                    revision = "Regular" # simplified
                    
                    # Construct row
                    row_data = {
                        'ID': id_counter,
                        'Name': player_full_name,
                        'Rating': rating,
                        'Position': pos,
                        'Pace': pace,
                        'Shooting': sho,
                        'Passing': pas,
                        'Dribbling': dri,
                        'Defending': def_,
                        'Physicality': phy,
                        'League': teamLeague[2] if len(teamLeague) > 2 else 'Unknown',
                        'Club': teamLeague[0] if len(teamLeague) > 0 else 'Unknown',
                        'Country': teamLeague[1] if len(teamLeague) > 1 else 'Unknown'
                    }
                    
                    # Fill missing columns with None/Empty
                    final_row = [row_data.get(c, '') for c in cardColumns]
                    Card.append(final_row)
                    id_counter += 1

                # Save Batch
                if Card:
                    df = pd.DataFrame(Card, columns=cardColumns)
                    df.to_csv(output_file, mode='a', header=False, index=False, encoding='utf-8')
                
                # Sleep to be polite
                time.sleep(1)

            except Exception as e:
                print(f"Error on page {page}: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pages", type=int, default=5, help="Number of pages to scrape")
    parser.add_argument("--output", default="data/raw_futbin.csv", help="Output file")
    args = parser.parse_args()
    
    scrape_futbin(max_pages=args.pages, output_file=args.output)
