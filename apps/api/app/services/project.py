from __future__ import annotations

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.project import ProjectRepository
from app.repositories.user import UserRepository


ALLOWED_PROJECT_STATUSES = {
    "draft",
    "open",
    "planning",
    "active",
    "paused",
    "completed",
    "cancelled",
    "archived",
}


class ProjectService:

    def __init__(
        self,
        session: AsyncSession,
        current_user: User | None = None,
    ):
        self.repository = ProjectRepository(session)
        self.user_repository = UserRepository(session)
        self.current_user = current_user

    def _require_owner_or_admin(self, project) -> None:
        """
        Ensure the current user is the project owner or an admin.
        """

        if self.current_user is None:
            raise ValueError(
                "Authentication required."
            )

        is_admin = (
            self.current_user.is_superuser
            or self.current_user.role == "admin"
        )

        if is_admin:
            return

        if project.owner_id == self.current_user.id:
            return

        raise ValueError(
            "You do not have permission to modify this project."
        )

    # ======================================================
    # CREATE PROJECT
    # ======================================================

    async def create_project(
        self,
        *,
        name: str,
        description: str | None,
        deadline: datetime | None,
        deliverables: list[str],
        evaluation_criteria: list[str],
        project_type: str,
        status: str,
        owner_id: str,
        organization_id: str | None,
    ):
        if status not in ALLOWED_PROJECT_STATUSES:
            raise ValueError("Invalid project status.")

        if self.current_user is not None:
            is_admin = (
                self.current_user.is_superuser
                or self.current_user.role == "admin"
            )

            if not is_admin and owner_id != self.current_user.id:
                raise ValueError(
                    "You can only create projects for yourself."
                )

        owner = await self.user_repository.get_by_id(
            owner_id
        )

        if not owner:
            raise ValueError(
                "Project owner does not exist."
            )

        return await self.repository.create(
            name=name,
            description=description,
            deadline=deadline,
            deliverables=deliverables,
            evaluation_criteria=evaluation_criteria,
            project_type=project_type,
            status=status,
            owner_id=owner_id,
            organization_id=organization_id,
        )

    # ======================================================
    # GET PROJECT
    # ======================================================

    async def get_project(
        self,
        project_id: str,
    ):

        project = await self.repository.get_by_id(
            project_id
        )

        if not project:
            raise ValueError(
                "Project does not exist."
            )

        return project

    # ======================================================
    # GET ALL PROJECTS
    # ======================================================

    async def get_projects(
        self,
        *,
        status: str | None = None,
        project_type: str | None = None,
        search_query: str | None = None,
    ):

        return await self.repository.get_all(
            status=status,
            project_type=project_type,
            search_query=search_query,
        )

    # ======================================================
    # GET OWNER PROJECTS
    # ======================================================

    async def get_owner_projects(
        self,
        owner_id: str,
    ):

        owner = await self.user_repository.get_by_id(
            owner_id
        )

        if not owner:
            raise ValueError(
                "Project owner does not exist."
            )

        return await self.repository.get_by_owner(
            owner_id
        )

    # ======================================================
    # UPDATE PROJECT
    # ======================================================

    async def update_project(
        self,
        project_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
        deadline: datetime | None = None,
        deliverables: list[str] | None = None,
        evaluation_criteria: list[str] | None = None,
        status: str | None = None,
        project_type: str | None = None,
    ):

        project = await self.get_project(
            project_id
        )

        self._require_owner_or_admin(project)

        if status is not None and status not in ALLOWED_PROJECT_STATUSES:
            raise ValueError(
                "Invalid project status."
            )

        return await self.repository.update(
            project,
            name=name,
            description=description,
            deadline=deadline,
            deliverables=deliverables,
            evaluation_criteria=evaluation_criteria,
            status=status,
            project_type=project_type,
        )

    # ======================================================
    # DELETE PROJECT
    # ======================================================

    async def delete_project(
        self,
        project_id: str,
    ):

        project = await self.get_project(
            project_id
        )

        self._require_owner_or_admin(project)

        await self.repository.delete(
            project
        )

        return {
            "success": True,
            "project_id": project_id,
        }