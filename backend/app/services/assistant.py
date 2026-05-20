from __future__ import annotations

from ..repositories.projects import ProjectRepository
from ..repositories.spatial import SpatialRepository
from ..schemas.assistant import AssistantRequest, AssistantResponse
from .analytics import AnalyticsService


class AssistantService:
    def __init__(
        self,
        analytics_service: AnalyticsService,
        project_repository: ProjectRepository,
        spatial_repository: SpatialRepository,
    ) -> None:
        self.analytics_service = analytics_service
        self.project_repository = project_repository
        self.spatial_repository = spatial_repository

    def chat(self, current_user: dict, payload: AssistantRequest) -> AssistantResponse:
        message = payload.message.lower()
        overview = self.analytics_service.dashboard_overview(current_user)
        latest_prediction = self.spatial_repository.get_latest_prediction(
            user_id=int(current_user["id"]),
            role=str(current_user["role"]),
            project_id=payload.project_id,
        )

        intent = "general"
        answer = (
            "Upload a clear site image, choose the correct coordinates, then review soil type, risk, suitability, "
            "confidence, and the suggested safer building location."
        )
        actions = [
            "Choose or type the exact site coordinates before finalizing the result.",
            "Check slope, elevation, and rainfall once more if the result does not look right.",
        ]

        if latest_prediction is not None:
            result = latest_prediction["payload"]
            soil_type = str(result.get("soil_type", latest_prediction["soil_type"]))
            risk_level = str(result.get("risk_level", latest_prediction["risk_level"]))
            suitability = float(result.get("suitability_score", latest_prediction["suitability_score"]))
            confidence = float(result.get("confidence_score", latest_prediction["confidence_score"]))
            suggestion = str(result.get("suggested_safe_building_location", "Review the highlighted safer location."))
            reason = str(result.get("placement_reason", "Compare this result with the visible terrain conditions."))
            uncertainty_note = str(result.get("uncertainty_note", "Use the current confidence value as a reliability check."))

            answer = (
                f"The latest uploaded site is classified as {soil_type} with {risk_level} risk, "
                f"{suitability:.2f} suitability, and {confidence:.2f}% confidence. "
                f"The current safer location suggestion is {suggestion}."
            )
            actions = [
                reason,
                uncertainty_note,
            ]

            if risk_level == "High":
                actions.append("Recheck slope and drainage or test a nearby point before treating this site as safe.")
            if confidence < 60:
                actions.append("Try a clearer image or more reliable field values to improve confidence.")

            if "risk" in message or "danger" in message or "safe" in message:
                intent = "risk_analysis"
                answer = (
                    f"This site currently reads as {risk_level} risk with a suitability score of {suitability:.2f}. "
                    f"{reason}"
                )
            elif "simple" in message or "explain" in message or "understand" in message:
                intent = "simple_explanation"
                answer = (
                    f"The model sees the soil as {soil_type}, combines that with the terrain values, marks the site as "
                    f"{risk_level} risk, and suggests {suggestion} as the safer building location."
                )
            elif "next" in message or "check" in message or "what should" in message:
                intent = "next_steps"
                answer = (
                    f"Check whether the suggested point {suggestion} matches the real terrain, then review the latest "
                    f"risk and confidence before choosing the final site."
                )
            elif "summary" in message or "short" in message:
                intent = "summary"
                answer = (
                    f"Latest result: {soil_type} soil, {risk_level} risk, suitability {suitability:.2f}, "
                    f"confidence {confidence:.2f}%, suggested point {suggestion}."
                )
        elif "map" in message or "route" in message or "location" in message:
            intent = "map_operations"
            answer = (
                "Type coordinates or click the map to select the site point. The dashboard now updates the form "
                "immediately when the point changes."
            )
            actions = [
                "Type coordinates in the map helper using the format latitude, longitude.",
                "Open Map Review only when you need a deeper point or area check.",
            ]

        project_reference = None
        if payload.project_id is not None:
            project_reference = self.project_repository.get_project(
                payload.project_id,
                user_id=int(current_user["id"]),
                role=str(current_user["role"]),
            )

        return AssistantResponse(
            answer=answer,
            intent=intent,
            actions=actions,
            references={
                "project": project_reference,
                "latest_prediction": latest_prediction,
                "summary": overview.model_dump(),
            },
        )
