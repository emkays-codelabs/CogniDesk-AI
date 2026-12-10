"""The S3 adapter keeps the same contract as local storage. A fake client: no AWS is called."""

import io

import pytest

from app.services.document_storage import S3DocumentStorage


class FakeS3:
    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], bytes] = {}

    def put_object(self, Bucket, Key, Body):  # noqa: N803 (boto3's names)
        self.objects[(Bucket, Key)] = Body

    def get_object(self, Bucket, Key):  # noqa: N803
        return {"Body": io.BytesIO(self.objects[(Bucket, Key)])}

    def delete_object(self, Bucket, Key):  # noqa: N803
        self.objects.pop((Bucket, Key), None)


async def test_put_get_delete():
    client = FakeS3()
    storage = S3DocumentStorage("bucket", client)

    await storage.put("tenant/doc/v1.txt", b"hello")
    assert await storage.get("tenant/doc/v1.txt") == b"hello"
    await storage.delete("tenant/doc/v1.txt")
    assert client.objects == {}


def test_a_bucket_name_is_required():
    with pytest.raises(ValueError, match="DOCUMENT_BUCKET"):
        S3DocumentStorage("", FakeS3())
