from dataclasses import dataclass


EMPTY_REQUEST = "Пришлите учебный запрос: тему, материал, ссылку или изображение."
IMAGE_TOO_LARGE = "Изображение слишком большое. Пришлите файл размером не более {max_megabytes} МБ."
UNSUPPORTED_IMAGE = "Поддерживаются изображения JPEG, PNG, WebP и GIF."


@dataclass(frozen=True)
class IncomingImage:
    filename: str
    content: bytes
