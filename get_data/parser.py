import asyncio

from sqlalchemy.dialects.postgresql import insert
from aiohttp import ClientSession
from lxml import html
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database import AsyncSessionLocal, Country, init_db


class WikiCountriesParser:
    def __init__(self):
        self.wiki_url = 'https://en.wikipedia.org/wiki/List_of_countries_and_dependencies_by_population_(United_Nations)'
        self.user_agent = 'Testing scraper/1.0 (alesout2019@outlook.com)'

    async def parse_countries(self) -> list[Country]:
        async with ClientSession(headers={'User-Agent': self.user_agent}) as session:
            async with session.get(self.wiki_url) as response:
                page_html = await response.text()

        tree = html.fromstring(page_html)                   # lxml would be faster than BeautifulSoup

        table = tree.xpath('//tbody')[0]                                    # first table on that page
        rows = table.xpath(".//tr[not(@class='static-row-numbers-norank')]")
        countries = []

        for row in rows:
            try:
                cells = row.xpath('.//td')
                name = cells[0].xpath('.//a/text()')[0].strip()
                population = int(cells[2].text_content().strip().replace(',', ''))
                region = cells[4].text_content().strip()
                countries.append(Country(name=name, population=population, region=region))
            except:                  # if any row is invalid, skip it
                pass

        return countries

    @staticmethod
    async def save_countries_to_db(session: AsyncSession, countries: list[Country]):
        """
        This will update data if the country already exists.
        Better than session.add_all(countries)
        """
        countries_dicts = [{'name': c.name, 'population': c.population, 'region': c.region} for c in countries]
        upsert_query = insert(Country).values(countries_dicts)
        upsert_query = upsert_query.on_conflict_do_update(
            index_elements=[Country.name],
            set_={
                'population': upsert_query.excluded.population,
                'region': upsert_query.excluded.region
            }
        )
        async with session.begin():
            await session.execute(upsert_query)


async def main():
    await init_db()

    parser = WikiCountriesParser()
    countries = await parser.parse_countries()
    async with AsyncSessionLocal() as session:
        await parser.save_countries_to_db(session, countries)
    print(f"Saved {len(countries)} countries to the database.")


if __name__ == '__main__':
    asyncio.run(main())