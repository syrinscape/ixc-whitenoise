import hashlib
import io
import os
import shutil
import tempfile
import unittest

import django
from django.conf import settings


if not settings.configured:
    settings.configure(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
            },
        },
        INSTALLED_APPS=['ixc_whitenoise'],
        MEDIA_ROOT='',
        MEDIA_URL='/media/',
        STATIC_URL='/static/',
    )

django.setup()


from django.core.files.base import File

from ixc_whitenoise.storage import UniqueStorage


PNG_CONTENT = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDRbinary\xff\x00'


class NamedBytesIO(io.BytesIO):
    name = '/path/that/does/not/exist'


class UniqueStorageTests(unittest.TestCase):

    def test_hashes_in_memory_text_without_reopening_it(self):
        content = File(io.TextIOWrapper(NamedBytesIO(b'logical text')))
        self.addCleanup(content.close)

        content_hash = hashlib.md5(b'logical text').hexdigest()

        self.assertEqual(
            content_hash,
            UniqueStorage().generate_content_hash(content),
        )

    def test_saves_named_binary_content_opened_with_default_mode(self):
        source = tempfile.NamedTemporaryFile(delete=False)
        self.addCleanup(os.unlink, source.name)
        source.write(PNG_CONTENT)
        source.close()

        content = File(open(source.name))
        self.addCleanup(content.close)

        content_hash = hashlib.md5(PNG_CONTENT).hexdigest()
        expected_name = 'dd/content/%s.png' % content_hash
        location = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, location)
        storage = UniqueStorage(location=location)

        self.assertEqual(
            expected_name,
            storage.get_unique_name(expected_name, content_hash),
        )
        self.assertEqual(expected_name, storage.save(expected_name, content))
        with storage.open(expected_name, 'rb') as saved:
            self.assertEqual(PNG_CONTENT, saved.read())
