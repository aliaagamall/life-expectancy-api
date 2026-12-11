from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# API field name -> column name the pipeline was trained on
COLUMN_MAP = {
    "under_five_deaths": "under-five_deaths",
    "hiv_aids": "hiv/aids",
    "thinness_1_19_years": "thinness__1-19_years",
    "thinness_5_9_years": "thinness_5-9_years",
}


class PredictionRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "status": "Developing",
                "adult_mortality": 263,
                "infant_deaths": 62,
                "alcohol": 0.01,
                "percentage_expenditure": 71.28,
                "hepatitis_b": 65,
                "measles": 1154,
                "bmi": 19.1,
                "under_five_deaths": 83,
                "polio": 6,
                "total_expenditure": 8.16,
                "diphtheria": 65,
                "hiv_aids": 0.1,
                "gdp": 584.26,
                "population": 33736494,
                "thinness_1_19_years": 17.2,
                "thinness_5_9_years": 17.3,
                "income_composition_of_resources": 0.479,
                "schooling": 10.1,
            }
        },
    )

    status: Literal["Developed", "Developing"]
    adult_mortality: float = Field(ge=0, le=1000, description="Deaths between ages 15-60 per 1000 population")
    infant_deaths: float = Field(ge=0, description="Number of infant deaths")
    alcohol: float = Field(ge=0, description="Alcohol consumption, litres per capita")
    percentage_expenditure: float = Field(ge=0, description="Health expenditure per capita")
    hepatitis_b: float = Field(ge=0, le=100, description="Hepatitis B immunization coverage (%)")
    measles: float = Field(ge=0, description="Reported measles cases")
    bmi: float = Field(ge=0, le=100, description="Average BMI of the population")
    under_five_deaths: float = Field(ge=0, description="Number of deaths under age five")
    polio: float = Field(ge=0, le=100, description="Polio immunization coverage (%)")
    total_expenditure: float = Field(ge=0, le=100, description="Government health expenditure (% of total)")
    diphtheria: float = Field(ge=0, le=100, description="Diphtheria (DTP3) immunization coverage (%)")
    hiv_aids: float = Field(ge=0, description="HIV/AIDS deaths per 1000 live births (ages 0-4)")
    gdp: float = Field(ge=0, description="GDP per capita (USD)")
    population: float = Field(gt=0, description="Total population")
    thinness_1_19_years: float = Field(ge=0, le=100, description="Thinness prevalence, ages 1-19 (%)")
    thinness_5_9_years: float = Field(ge=0, le=100, description="Thinness prevalence, ages 5-9 (%)")
    income_composition_of_resources: float = Field(ge=0, le=1, description="Human Development Index (0-1)")
    schooling: float = Field(ge=0, le=30, description="Average years of schooling")

    def to_model_input(self) -> dict:
        """Rename API fields to the column names the pipeline expects."""
        return {COLUMN_MAP.get(k, k): v for k, v in self.model_dump().items()}


class PredictionResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False,
        json_schema_extra={

    predicted_life_expectancy: float
    unit: str = "years"
    model_name: str
    model_version: str