from mcp.server.fastmcp import FastMCP
import requests, dotenv, os
dotenv.load_dotenv()

mcp = FastMCP("mcp-demo")
OPENWEATHER_API_KEY = os.environ['OPENWEATHER_API_KEY']

@mcp.tool()
def get_weather(city: str) -> str:
    """
    Get current weather for a city.
    """

    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={OPENWEATHER_API_KEY}&units=metric"

    response = requests.get(url)

    if response.status_code != 200:
        return "Failed to fetch weather data"

    data = response.json()
    print(data)

    return f"""
    City: {city}
    Temperature: {data['main']['temp']}
    Condition: {data['weather'][0]['description']}
    """

def main():
    mcp.run(transport="streamable-http")

if __name__ == "__main__":
    main()