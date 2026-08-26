from pydantic import BaseModel, Field
from typing import Literal


class Fact(BaseModel):
    subject: str
    type: Literal["identity", "location", "work", "preference", "relationship", "activity"]
    key: str
    value: str
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)

class FactList(BaseModel):
    facts: list[Fact]

if __name__ == "__main__":
    # 1. valid
    print(Fact(subject="Ahmad", type="location", key="city", value="Dubai"))

    # 2. string confidence — should coerce to float
    print(Fact(subject="Ahmad", type="work", key="role", value="client", confidence="0.9"))

    # 3. bad type — should raise
    print(Fact(subject="Ahmad", type="person", key="role", value="client"))