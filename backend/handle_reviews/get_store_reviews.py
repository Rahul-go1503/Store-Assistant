from langchain_openai import AzureChatOpenAI
import requests
import json
import pyodbc, os

def load_config():
    with open("config.json") as f:
        return json.load(f)
    

def get_llm_response(config, query):
    
    llm= AzureChatOpenAI(azure_deployment = config["AZURE_DEPLOYMENT"],
                    openai_api_type = config['OPENAI_API_TYPE'],
                    openai_api_key = config['OPENAI_API_KEY'],
                    azure_endpoint = config['AZURE_ENDPOINT'],
                    openai_api_version = config['OPENAI_API_VERSION'],
                    temperature = 0
                    )
    
    response = llm.invoke(query)
    return response.content
    

# Connect to MSSQL
def fetch_store_names():
    """Fetch store names from SQL Server using values from environment variables."""

    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={os.getenv('SQL_SERVER', 'localhost')};"
        f"DATABASE={os.getenv('SQL_DATABASE')};"
        f"UID={os.getenv('MSSQL_USERNAME')};"
        f"PWD={os.getenv('SQL_PASSWORD')}"
    )

    query = """
        SELECT 
            [store id] AS store_id, 
            [full address] AS full_address, 
            [geo location id] AS geo_location_id 
        FROM dbo.store_info 
        WHERE [store id] IN ('Store4', 'Store5')
    """

    store_list = []

    try:
        with pyodbc.connect(conn_str) as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            rows = cursor.fetchall()

            for row in rows:
                store_list.append({
                    "store_id": row[0],
                    "full_address": row[1],
                    "geo_location_id": row[2]
                })

    except pyodbc.Error as e:
        print(f"Database error: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")

    return store_list


def get_store_reviews(config, full_address, store_name ):
    """Fetch customer reviews from Google Maps Reviews via SerpAPI"""
    
    # Step 1: Get data_id for the address
    search_url = "https://serpapi.com/search.json"
    search_params = {
        "engine": "google_maps",
        "q": f"Sainbury's {full_address}",  # full address as query
        "api_key": config["SERPER_API_KEY"]
    }
    
    search_response = requests.get(search_url, params=search_params)

    if search_response.status_code != 200:
        return {"error": f"SerpAPI address search failed: {search_response.text}"}

    search_data = search_response.json()
    local_results = search_data.get("local_results", [])

    if not local_results:
        return {"error": f"No results found for {full_address}"}

    # Step 2: Extract primary store info
    top_result = local_results[0]
    data_id = top_result.get("data_id")
    avg_rating = top_result.get("rating")
    total_reviews = top_result.get("reviews")
    address = top_result.get("address")

    result = {
        "store": store_name or full_address,
        "address": address,
        "average_rating": avg_rating,
        "total_reviews": total_reviews,
        "data_id": data_id
    }

    if not data_id:
        print(f"No data_id found for {store_name}")
        return

    all_reviews = []
    next_page_token = None
    print(f"Fetching reviews for: {store_name}")

    while True:
        reviews_url = "https://serpapi.com/search.json"
        reviews_params = {
            "engine": "google_maps_reviews",
            "data_id": data_id,
            "api_key": config["SERPER_API_KEY"]
        }
        if next_page_token:
            reviews_params["next_page_token"] = next_page_token
            reviews_params["num"] = 20

        reviews_response = requests.get(reviews_url, params=reviews_params)
        if reviews_response.status_code != 200:
            print(f"Failed to fetch reviews for {store_name}")
            break

        reviews_data = reviews_response.json()
        reviews = reviews_data.get("reviews", [])
        all_reviews.extend(reviews)

        # Handle pagination
        pagination = reviews_data.get("serpapi_pagination", {})
        next_page_token = pagination.get("next_page_token")

        if not next_page_token:
            break  # No more pages

    # --- Save JSON ---
    os.makedirs("data/reviews_json", exist_ok=True)
    filename = f"data/reviews_json/{store_name.replace(' ', '_')}.json"

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(all_reviews, f, ensure_ascii=False, indent=4)

    print(f"Saved {len(all_reviews)} reviews for {store_name} -> {filename}")
        

def main():
    config = load_config()
    store_list = fetch_store_names(config)

    for store in store_list:
        print(f"Fetching reviews for: {store['store_id']}")
        get_store_reviews(config, store["full_address"], store["store_id"])


if __name__ == "__main__":
    main()