"""Validated product records shared by drafts, publications and external readers."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProductAttribute(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)
    value: str = Field(min_length=1, max_length=1000)
    unit: str = Field(default="", max_length=40)
    condition: str = Field(default="", max_length=1000)
    evidence: str = Field(default="", max_length=500)


class ProductArticle(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    title: str = Field(min_length=1, max_length=160)
    kind: Literal["guide", "faq", "notes"] = "guide"
    body: str = Field(max_length=40000)


class ProductContent(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    schema_version: Literal["product.v1"] = "product.v1"
    overview: str = Field(default="", max_length=5000)
    attributes: list[ProductAttribute] = Field(default_factory=list, max_length=100)
    documents: list[ProductArticle] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def bounded(self):
        if len({d.id for d in self.documents}) != len(self.documents):
            raise ValueError("文档标识不能重复")
        if len(self.model_dump_json()) > 80000:
            raise ValueError("规范知识超过 80000 字符，请拆分产品资料")
        return self


def render_content(content):
    value = ProductContent.model_validate(content)
    sections = [value.overview] if value.overview else []
    if value.attributes:

        def cell(text):
            return text.replace("|", "／").replace("\n", " ")

        rows = ["| 属性 | 值 | 单位 | 适用条件 | 依据 |", "|---|---|---|---|---|"]
        rows.extend(
            "| "
            + " | ".join(
                cell(t) for t in (a.name, a.value, a.unit, a.condition, a.evidence)
            )
            + " |"
            for a in value.attributes
        )
        sections.append("## 产品属性\n\n" + "\n".join(rows))
    sections.extend(
        "## " + d.title + "\n\n" + d.body for d in value.documents if d.body
    )
    return "\n\n".join(sections)
