import asyncio

from sqlalchemy import select, func, and_, Row
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from shared.database import AsyncSessionLocal, init_db, Country

async def aggregate_countries_data(session: AsyncSession) -> list[Row]:
    max_country = aliased(Country)
    min_country = aliased(Country)

    stats_subq = (
        select(
            Country.region,
            func.sum(Country.population).label("total_pop"),
            func.max(Country.population).label("max_pop"),
            func.min(Country.population).label("min_pop"),
        )
        .group_by(Country.region)
        .subquery()
    )

    query = (
        select(
            stats_subq.c.region,
            stats_subq.c.total_pop,
            max_country.name,
            stats_subq.c.max_pop,
            min_country.name,
            stats_subq.c.min_pop
        )
        .join(
            max_country,
            and_(
                max_country.region == stats_subq.c.region,
                max_country.population == stats_subq.c.max_pop
            )
        )
        .join(
            min_country,
            and_(
                min_country.region == stats_subq.c.region,
                min_country.population == stats_subq.c.min_pop
            )
        )
        .order_by(stats_subq.c.region)
    )
    async with session:
        results = await session.execute(query)
        return list(results.all())


async def main():
    await init_db()

    async with AsyncSessionLocal() as session:
        aggregated_data = await aggregate_countries_data(session)

    for row in aggregated_data:
        region, total_pop, max_country_name, max_pop, min_country_name, min_pop = row
        print(f"Region: {region}")
        print(f"  Total population: {total_pop}")
        print(f"  Most populated country: {max_country_name} ({max_pop} persons)")
        print(f"  Least populated country: {min_country_name} ({min_pop} persons)")
        print()


if __name__ == "__main__":
    asyncio.run(main())