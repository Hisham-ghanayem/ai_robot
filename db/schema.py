from pydantic import BaseModel, Field
from typing import Literal, get_args

# the ONE place the six types are defined
FactType = Literal["identity", "location", "work", "preference", "relationship", "activity"]

# derived from the Literal above — never written twice
VALID_TYPES = list(get_args(FactType))


class Fact(BaseModel):
    subject: str
    type: FactType
    key: str
    value: str
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)

class FactList(BaseModel):
    facts: list[Fact]

if __name__ == "__main__":
    # confirm the derived list is correct
    print("VALID_TYPES:", VALID_TYPES)

    # 1. valid
    print(Fact(subject="Ahmad", type="location", key="city", value="Dubai"))
    # 2. string confidence — should coerce to float
    print(Fact(subject="Ahmad", type="work", key="role", value="client", confidence="0.9"))
    # 3. bad type — should raise (execution stops here, that's expected)
    print(Fact(subject="Ahmad", type="person", key="role", value="client"))