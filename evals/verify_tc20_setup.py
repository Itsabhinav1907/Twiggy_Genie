
import asyncio
from evals.run_evaluation import (
    create_test_user,
    prepare_test_state,
    get_test_profile
)

async def main():
    profile = await get_test_profile("TC20")
    token = await create_test_user(**profile)
    await prepare_test_state("TC20", token)

asyncio.run(main())
