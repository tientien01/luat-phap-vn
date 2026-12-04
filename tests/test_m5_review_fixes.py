from datetime import date
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from luatgt.api.main import create_app
from luatgt.generation import Passage
from luatgt.generation.prompts import messages
from luatgt.generation.verify import verify


@pytest.fixture
def fine_passages() -> tuple[Passage, Passage]:
    return (
        Passage(
            text="Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng",
            document_id="168/2024/NĐ-CP",
            provision_ids=("168/2024/NĐ-CP#D7.K7.c",),
        ),
        Passage(
            text="Phạt tiền từ 8.000.000 đồng đến 10.000.000 đồng",
            document_id="168/2024/NĐ-CP",
            provision_ids=("168/2024/NĐ-CP#D7.K9.a",),
        ),
    )


def test_empty_answer_is_never_verified(fine_passages: tuple[Passage, Passage]) -> None:
    # Sources: SPEC §7.2 step 6, US-06 AC2, and review finding 1.
    corpus_ids = {pid for passage in fine_passages for pid in passage.provision_ids}

    assert verify("", fine_passages, corpus_ids).ok is False


def test_fine_amount_must_occur_in_cited_source(
    fine_passages: tuple[Passage, Passage],
) -> None:
    # Sources: SPEC §7.2 step 6, M5 plan step 5, and review finding 2.
    corpus_ids = {pid for passage in fine_passages for pid in passage.provision_ids}
    citation = "điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP"
    supported = f"Theo {citation}, mức phạt là 4.000.000 đồng."
    unsupported = f"Theo {citation}, mức phạt là 8.000.000 đồng."

    assert verify(supported, fine_passages, corpus_ids).ok is True
    assert verify(unsupported, fine_passages, corpus_ids).ok is False


def test_user_prompt_includes_as_of_only_when_provided() -> None:
    # Sources: SPEC §7.2 step 5 and review finding 3.
    question = "Xe máy vượt đèn đỏ bị phạt bao nhiêu?"
    current = date(2026, 12, 2)
    default = messages(question, current)
    default_user_message = next(
        message["content"] for message in default if message["role"] == "user"
    )
    assert "01/06/2024" not in default_user_message

    dated = messages(question, current, as_of=date(2024, 6, 1))
    dated_user_message = next(
        message["content"] for message in dated if message["role"] == "user"
    )
    assert "01/06/2024" in dated_user_message


def test_api_rejects_non_iso_date_and_non_boolean_stream_before_pipeline() -> None:
    # Sources: SPEC §9, M5 plan step 7, and review finding 4.
    pipeline = Mock()
    pipeline.answer.side_effect = RuntimeError("Invalid request reached the pipeline")

    with TestClient(create_app(pipeline)) as client:
        as_of_response = client.post(
            "/api/ask", json={"question": "x", "as_of": 1735689600}
        )
        stream_response = client.post(
            "/api/ask", json={"question": "x", "stream": "off"}
        )

    assert (
        as_of_response.status_code,
        stream_response.status_code,
        pipeline.answer.call_count,
    ) == (
        422,
        422,
        0,
    )


def test_api_validation_error_does_not_echo_overlong_question() -> None:
    # Sources: M5 plan step 7 and review finding 5.
    question = "q" * 1001
    with TestClient(create_app(Mock())) as client:
        response = client.post("/api/ask", json={"question": question})

    assert response.status_code == 422
    echoed_question = question in response.text
    assert not echoed_question, "Validation error echoed the submitted question"
