import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = Path(tempfile.gettempdir()) / "documind_deployment_test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"

from app import auth  # noqa: E402
from app.routers import chat, dashboard, documents, insights  # noqa: E402
from app.services import ai_service  # noqa: E402


class _AuthResponse:
    def __init__(self, value):
        self.value = value

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None

    def read(self):
        return json.dumps(self.value).encode("utf-8")


class DeploymentConfigurationTests(unittest.TestCase):
    def test_api_routers_require_authenticated_user(self):
        for router in (chat.router, dashboard.router, documents.router, insights.router):
            with self.subTest(router=router.tags):
                self.assertIn(
                    auth.require_authenticated_user,
                    [dependency.dependency for dependency in router.dependencies],
                )

    def test_production_auth_rejects_missing_bearer_token(self):
        with (
            patch.object(auth, "AUTH_REQUIRED", True),
            patch.object(auth, "SUPABASE_URL", "https://example.supabase.co"),
            patch.object(auth, "SUPABASE_ANON_KEY", "public-key"),
            patch.object(auth, "DOCUMIND_ALLOWED_USER_ID", "allowed-user"),
        ):
            with self.assertRaises(HTTPException) as raised:
                auth.require_authenticated_user(None)
        self.assertEqual(raised.exception.status_code, 401)

    def test_production_auth_allows_only_the_configured_user(self):
        credentials = auth.HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="valid-session-token",
        )
        with (
            patch.object(auth, "AUTH_REQUIRED", True),
            patch.object(auth, "SUPABASE_URL", "https://example.supabase.co"),
            patch.object(auth, "SUPABASE_ANON_KEY", "public-key"),
            patch.object(auth, "DOCUMIND_ALLOWED_USER_ID", "allowed-user"),
            patch.object(
                auth,
                "urlopen",
                return_value=_AuthResponse({"id": "allowed-user", "email": "owner@example.com"}),
            ) as request,
        ):
            user = auth.require_authenticated_user(credentials)

        self.assertEqual(user["id"], "allowed-user")
        self.assertEqual(
            request.call_args.args[0].get_header("Authorization"),
            "Bearer valid-session-token",
        )

    def test_production_auth_rejects_other_users(self):
        credentials = auth.HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="valid-session-token",
        )
        with (
            patch.object(auth, "AUTH_REQUIRED", True),
            patch.object(auth, "SUPABASE_URL", "https://example.supabase.co"),
            patch.object(auth, "SUPABASE_ANON_KEY", "public-key"),
            patch.object(auth, "DOCUMIND_ALLOWED_USER_ID", "allowed-user"),
            patch.object(
                auth,
                "urlopen",
                return_value=_AuthResponse({"id": "different-user"}),
            ),
        ):
            with self.assertRaises(HTTPException) as raised:
                auth.require_authenticated_user(credentials)
        self.assertEqual(raised.exception.status_code, 403)

    def test_openai_compatible_embedding_response_is_ordered_and_dimension_checked(self):
        vectors = [[float(index)] * ai_service.EMBEDDING_DIMENSIONS for index in (1, 0)]
        response = {
            "data": [
                {"index": 1, "embedding": vectors[0]},
                {"index": 0, "embedding": vectors[1]},
            ]
        }
        with (
            patch.object(ai_service, "AI_PROVIDER", "openai_compatible"),
            patch.object(ai_service, "_openai_request", return_value=response) as request,
        ):
            result = ai_service.create_embeddings(["first", "second"])

        self.assertEqual(result, [vectors[1], vectors[0]])
        self.assertEqual(request.call_args.args[0], "/embeddings")
        self.assertEqual(
            request.call_args.args[1]["dimensions"],
            ai_service.EMBEDDING_DIMENSIONS,
        )

    def test_openai_compatible_chat_response_uses_json_content(self):
        response = {
            "choices": [
                {"message": {"content": '{"answer":"Grounded answer","evidence_status":"sufficient"}'}}
            ]
        }
        context = [
            {
                "filename": "policy.txt",
                "page_number": 1,
                "content": "The policy requires approval.",
                "relevance": 95.0,
            }
        ]
        with (
            patch.object(ai_service, "AI_PROVIDER", "openai_compatible"),
            patch.object(ai_service, "_openai_request", return_value=response) as request,
        ):
            result = ai_service.generate_answer("What is required?", context)

        self.assertEqual(result["answer"], "Grounded answer")
        self.assertEqual(request.call_args.args[0], "/chat/completions")
        self.assertEqual(
            request.call_args.args[1]["response_format"],
            {"type": "json_object"},
        )


if __name__ == "__main__":
    unittest.main()
