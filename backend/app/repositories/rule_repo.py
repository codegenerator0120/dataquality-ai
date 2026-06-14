from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.quality_rule import QualityRule, RuleStatus, RuleSource
from app.schemas.rule import QualityRuleCreate, QualityRuleUpdate, AIGeneratedRule
from app.utils.rule_utils import rules_are_equivalent
import uuid


class RuleRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: QualityRuleCreate) -> QualityRule:
        rule = QualityRule(id=str(uuid.uuid4()), **data.model_dump())
        self.db.add(rule)
        await self.db.commit()
        await self.db.refresh(rule)
        return rule

    async def find_equivalent_rule(
        self,
        data_source_id: str,
        table_name: str,
        rule: AIGeneratedRule,
    ) -> QualityRule | None:
        existing_rules = await self.list_by_table(data_source_id, table_name, active_only=True)
        for existing in existing_rules:
            if rules_are_equivalent(existing, rule):
                return existing
        return None

    async def bulk_create_from_ai(
        self,
        data_source_id: str,
        table_metadata_id: str,
        table_name: str,
        rules: list[AIGeneratedRule],
        source: RuleSource = RuleSource.AI_GENERATED,
        natural_language_input: str | None = None,
    ) -> list[QualityRule]:
        existing_rules = await self.list_by_table(data_source_id, table_name, active_only=True)
        created: list[QualityRule] = []
        seen: list[QualityRule | AIGeneratedRule] = list(existing_rules)

        for rule in rules:
            if any(rules_are_equivalent(existing, rule) for existing in seen if isinstance(existing, QualityRule)):
                continue
            if any(rules_are_equivalent(existing, rule) for existing in created):
                continue

            db_rule = QualityRule(
                id=str(uuid.uuid4()),
                data_source_id=data_source_id,
                table_metadata_id=table_metadata_id,
                table_name=table_name,
                column_name=rule.column_name,
                rule_type=rule.rule_type,
                expectation_type=rule.expectation_type,
                expectation_kwargs=rule.expectation_kwargs,
                description=rule.description,
                reasoning=rule.reasoning,
                confidence_score=rule.confidence_score,
                status=RuleStatus.SUGGESTED,
                source=source,
                natural_language_input=natural_language_input,
            )
            self.db.add(db_rule)
            created.append(db_rule)
            seen.append(rule)

        if created:
            await self.db.commit()
            for r in created:
                await self.db.refresh(r)
        return created

    async def get_by_id(self, rule_id: str) -> QualityRule | None:
        result = await self.db.execute(select(QualityRule).where(QualityRule.id == rule_id))
        return result.scalar_one_or_none()

    async def list_by_table(
        self,
        data_source_id: str,
        table_name: str,
        status: RuleStatus | None = None,
        active_only: bool = True,
    ) -> list[QualityRule]:
        query = select(QualityRule).where(
            QualityRule.data_source_id == data_source_id,
            QualityRule.table_name == table_name,
        )
        if active_only:
            query = query.where(QualityRule.is_active == True)
        if status:
            query = query.where(QualityRule.status == status)
        result = await self.db.execute(query.order_by(QualityRule.created_at.desc()))
        return list(result.scalars().all())

    async def list_active_accepted(self, data_source_id: str, table_name: str) -> list[QualityRule]:
        accepted_statuses = (RuleStatus.ACCEPTED.value, RuleStatus.EDITED.value)
        result = await self.db.execute(
            select(QualityRule).where(
                QualityRule.data_source_id == data_source_id,
                QualityRule.table_name == table_name,
                QualityRule.is_active.is_(True),
                QualityRule.status.in_(accepted_statuses),
            )
        )
        return list(result.scalars().all())

    async def update(self, rule_id: str, data: QualityRuleUpdate) -> QualityRule | None:
        rule = await self.get_by_id(rule_id)
        if not rule:
            return None
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(rule, field, value)
        await self.db.commit()
        await self.db.refresh(rule)
        return rule

    async def update_status(self, rule_id: str, status: RuleStatus) -> QualityRule | None:
        rule = await self.get_by_id(rule_id)
        if not rule:
            return None
        rule.status = status
        await self.db.commit()
        await self.db.refresh(rule)
        return rule

    async def delete(self, rule_id: str) -> bool:
        rule = await self.get_by_id(rule_id)
        if not rule:
            return False
        await self.db.delete(rule)
        await self.db.commit()
        return True
