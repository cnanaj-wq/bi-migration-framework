"""Contrat de données du backlog; validation locale sans accès GitHub."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
TaskID = Annotated[str, StringConstraints(pattern=r'^LAB\d{2}-\d{3}$')]
Phase = Annotated[str, StringConstraints(pattern=r'^LAB (0[0-9]|1[0-3])$')]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


class Project(StrictModel):
    name: Text
    owner: Text
    repository: Text
    version: Text
    schema_version: Literal['1.0']
    description: Text
    business_value: Text


class Issue(StrictModel):
    id: TaskID
    title: Text
    phase: Phase
    priority: Literal['P0', 'P1', 'P2']
    initial_status: Literal['Backlog', 'Todo', 'In Progress', 'Done']
    description: Text
    business_value: Text
    requirement_ids: list[Text] = Field(min_length=1)
    acceptance_criteria: list[Text] = Field(min_length=1)
    validation_evidence: list[Text]
    tags: list[Text] = Field(min_length=1)
    dependencies: list[TaskID]


class Backlog(StrictModel):
    project: Project
    issues: list[Issue] = Field(min_length=1)

    @model_validator(mode='after')
    def validate_graph(self):
        tasks = {t.id: t for t in self.issues}
        if len(tasks) != len(self.issues):
            raise ValueError('Duplicate backlog ID')
        for t in self.issues:
            if t.id[:5] != t.phase.replace(' ', ''):
                raise ValueError(f'{t.id}: inconsistent phase')
            if t.initial_status == 'Done' and not t.validation_evidence:
                raise ValueError(f'{t.id}: Done requires evidence')
            if len(set(t.dependencies)) != len(t.dependencies):
                raise ValueError(f'{t.id}: duplicate dependency')
            if set(t.dependencies) - tasks.keys():
                raise ValueError(f'{t.id}: unknown dependency')
        active, visited = set(), set()

        def visit(key):
            if key in active:
                raise ValueError(f'Dependency cycle: {key}')
            if key not in visited:
                active.add(key)
                for dep in tasks[key].dependencies:
                    visit(dep)
                active.remove(key)
                visited.add(key)

        for key in tasks:
            visit(key)
        return self
