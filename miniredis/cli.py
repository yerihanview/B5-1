"""Mini Redis CLI — 명령 파싱, 실행, Redis 스타일 출력.

미션 §4-5 요구
--------------
- 프롬프트 `mini-redis> `, `exit`/`quit` 종료
- 공백 없는 값과 큰따옴표로 감싼 값 모두 지원
- 에러 표준 4종 문구를 **글자 단위로** 일치

파서는 `shlex` 를 쓰지 않고 직접 만들었다. 큰따옴표 안의 공백·이스케이프(`\\"`, `\\\\`)를
지원하고, 닫히지 않은 따옴표는 프로토콜 오류로 처리한다. 디스패치는 `dict` 대신
if/elif 체인이다(미션 §7 의 `dict`/`set`/`collections` 금지 준수).

확장 명령(미션에 없음, README 에 명시): `HELP`, `SORTEDKEYS`, `PUBSUB`.
미션 요구 명령의 출력 형식에는 영향이 없고, 보너스 과제(이진 탐색 트리·Pub/Sub)를
CLI 에서 확인하기 위해 두었다.
"""

import sys

from .engine import IntegerError, MiniRedis, OutOfMemoryError

#: REPL 프롬프트(미션 §4-5 지정 문자열).
PROMPT = "mini-redis> "

ERROR_UNKNOWN_COMMAND = "(error) ERR unknown command '{command}'"
ERROR_WRONG_ARITY = "(error) ERR wrong number of arguments for '{command}' command"
ERROR_NOT_INTEGER = "(error) ERR value is not an integer or out of range"
ERROR_OUT_OF_MEMORY = "(error) OOM command not allowed when used_memory > 'maxmemory'"
ERROR_PROTOCOL = "(error) ERR Protocol error: unbalanced quotes in request"
ERROR_CONFIG_PARAMETER = "(error) ERR Unsupported CONFIG parameter: '{parameter}'"
ERROR_INFO_SECTION = "(error) ERR unsupported INFO section '{section}'"
ERROR_PUBSUB_SUBCOMMAND = "(error) ERR unknown subcommand '{subcommand}' for PUBSUB"

#: 미션에 없는 확장 명령 — README·RTM 에 확장으로 표기한다.
HELP_LINES = [
    "SET key value            값 저장 (LRU 갱신, 기존 TTL 삭제)",
    "GET key                  값 조회 (성공 시 LRU 갱신)",
    "DEL key                  키 삭제 (데이터·TTL·LRU 동시 제거)",
    "EXISTS key               키 존재 여부",
    "DBSIZE                   전체 키 수",
    "KEYS                     전체 키 목록",
    "CONFIG SET maxmemory N   최대 메모리(바이트, 0=무제한)",
    "INFO memory              used_memory / maxmemory / evicted_keys",
    "EXPIRE key seconds       만료 시간 설정 (0 이하면 즉시 삭제)",
    "TTL key                  남은 초 (-2 없음, -1 만료 없음)",
    "PUBLISH channel message  채널로 메시지 발행",
    "SUBSCRIBE channel        채널 구독",
    "PUBSUB CHANNELS|NUMSUB ch|QUEUE ch|DRAIN ch   Pub/Sub 조회(확장)",
    "SORTEDKEYS               키를 BST 중위 순회 순서(오름차순)로 출력(확장)",
    "HELP                     이 도움말",
    "EXIT | QUIT              종료",
]


class ParseError(Exception):
    """토큰화 실패(닫히지 않은 따옴표)."""


def tokenize(line):
    """한 줄을 토큰 목록으로 나눈다. 큰따옴표 안의 공백과 이스케이프를 지원한다.

    >>> tokenize('SET user:1 "Alice"')
    ['SET', 'user:1', 'Alice']
    >>> tokenize('SET greeting "Hello World"')
    ['SET', 'greeting', 'Hello World']
    >>> tokenize('  SET  k  ""  ')
    ['SET', 'k', '']
    """
    tokens = []
    buffer = []
    started = False
    in_quote = False
    index = 0
    length = len(line)
    while index < length:
        character = line[index]
        if in_quote:
            if character == "\\" and index + 1 < length:
                # \" 와 \\ 만 이스케이프로 해석한다(값 안의 역슬래시 보존).
                following = line[index + 1]
                if following == '"' or following == "\\":
                    buffer.append(following)
                    index += 2
                    continue
                buffer.append(character)
                index += 1
                continue
            if character == '"':
                in_quote = False
                index += 1
                continue
            buffer.append(character)
            index += 1
            continue
        if character == " " or character == "\t" or character == "\r" or character == "\n":
            if started:
                tokens.append("".join(buffer))
                buffer = []
                started = False
            index += 1
            continue
        if character == '"':
            in_quote = True
            started = True
            index += 1
            continue
        buffer.append(character)
        started = True
        index += 1
    if in_quote:
        raise ParseError("unbalanced quotes in request")
    if started:
        tokens.append("".join(buffer))
    return tokens


def _quote(value):
    """큰따옴표와 역슬래시를 이스케이프한 문자열을 돌려준다."""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def format_bulk_array(items):
    """Redis 스타일 배열 출력: `1. "값"`, 비면 `(empty array)`."""
    if not items:
        return ["(empty array)"]
    lines = []
    position = 1
    for item in items:
        lines.append(f"{position}. {_quote(item)}")
        position += 1
    return lines


def format_pairs(pairs):
    """Pub/Sub 대기 메시지 출력: `1. "subscriber-1 <- hello"`, 비면 `(empty array)`."""
    if not pairs:
        return ["(empty array)"]
    lines = []
    position = 1
    for subscriber_id, message in pairs:
        rendered = _quote(f"{subscriber_id} <- {message}")
        lines.append(f"{position}. {rendered}")
        position += 1
    return lines


def _wrong_arity(command):
    """인자 개수 오류 한 줄."""
    return [ERROR_WRONG_ARITY.format(command=command)]


def _integer_error():
    """정수 파싱 오류 한 줄."""
    return [ERROR_NOT_INTEGER]


def execute(engine, line):
    """한 줄을 실행하고 `(출력 줄 목록, 종료 여부)` 를 돌려준다."""
    try:
        tokens = tokenize(line)
    except ParseError:
        return [ERROR_PROTOCOL], False
    if not tokens:
        return [], False

    typed_command = tokens[0]
    command = typed_command.upper()
    arguments = tokens[1:]

    if command == "EXIT" or command == "QUIT":
        return [], True

    if command == "SET":
        if len(arguments) != 2:
            return _wrong_arity(typed_command), False
        try:
            return [engine.set(arguments[0], arguments[1])], False
        except OutOfMemoryError:
            return [ERROR_OUT_OF_MEMORY], False

    if command == "GET":
        if len(arguments) != 1:
            return _wrong_arity(typed_command), False
        value = engine.get(arguments[0])
        if value is None:
            return ["(nil)"], False
        return [_quote(value)], False

    if command == "DEL":
        if len(arguments) != 1:
            return _wrong_arity(typed_command), False
        return [f"(integer) {engine.delete(arguments[0])}"], False

    if command == "EXISTS":
        if len(arguments) != 1:
            return _wrong_arity(typed_command), False
        return [f"(integer) {engine.exists(arguments[0])}"], False

    if command == "DBSIZE":
        if arguments:
            return _wrong_arity(typed_command), False
        return [f"(integer) {engine.dbsize()}"], False

    if command == "KEYS":
        if arguments:
            return _wrong_arity(typed_command), False
        return format_bulk_array(engine.keys()), False

    if command == "SORTEDKEYS":
        # 확장 명령: BST 중위 순회로 키를 오름차순 정렬해 보여 준다(보너스 4 연결).
        if arguments:
            return _wrong_arity(typed_command), False
        return format_bulk_array(engine.sorted_keys()), False

    if command == "CONFIG":
        if len(arguments) != 3:
            return _wrong_arity(typed_command), False
        if arguments[0].upper() != "SET":
            return [ERROR_CONFIG_PARAMETER.format(parameter=arguments[0])], False
        if arguments[1].lower() != "maxmemory":
            return [ERROR_CONFIG_PARAMETER.format(parameter=arguments[1])], False
        try:
            return [engine.config_set_maxmemory(arguments[2])], False
        except IntegerError:
            return _integer_error(), False

    if command == "INFO":
        if len(arguments) != 1:
            return _wrong_arity(typed_command), False
        if arguments[0].lower() != "memory":
            return [ERROR_INFO_SECTION.format(section=arguments[0])], False
        return engine.info_memory(), False

    if command == "EXPIRE":
        if len(arguments) != 2:
            return _wrong_arity(typed_command), False
        try:
            return [f"(integer) {engine.expire(arguments[0], arguments[1])}"], False
        except IntegerError:
            return _integer_error(), False

    if command == "TTL":
        if len(arguments) != 1:
            return _wrong_arity(typed_command), False
        return [f"(integer) {engine.ttl(arguments[0])}"], False

    if command == "PUBLISH":
        if len(arguments) != 2:
            return _wrong_arity(typed_command), False
        return [f"(integer) {engine.publish(arguments[0], arguments[1])}"], False

    if command == "SUBSCRIBE":
        if len(arguments) != 1:
            return _wrong_arity(typed_command), False
        return [f"(integer) {engine.subscribe(arguments[0])}"], False

    if command == "PUBSUB":
        if len(arguments) < 1:
            return _wrong_arity(typed_command), False
        subcommand = arguments[0].upper()
        if subcommand == "CHANNELS":
            if len(arguments) != 1:
                return _wrong_arity(typed_command), False
            return format_bulk_array(engine.pubsub_channels()), False
        if len(arguments) != 2:
            return _wrong_arity(typed_command), False
        channel = arguments[1]
        if subcommand == "NUMSUB":
            return [f"(integer) {engine.pubsub_numsub(channel)}"], False
        if subcommand == "QUEUE":
            return format_pairs(engine.pubsub_pending(channel)), False
        if subcommand == "DRAIN":
            return format_pairs(engine.pubsub_drain(channel)), False
        return [ERROR_PUBSUB_SUBCOMMAND.format(subcommand=arguments[0])], False

    if command == "HELP":
        return HELP_LINES, False

    return [ERROR_UNKNOWN_COMMAND.format(command=typed_command)], False


def run_repl(engine=None, input_stream=None, output_stream=None):
    """프롬프트를 찍고 한 줄씩 실행하는 REPL. EOF·exit·quit 이면 0 을 돌려준다."""
    redis = engine if engine is not None else MiniRedis()
    source = input_stream if input_stream is not None else sys.stdin
    sink = output_stream if output_stream is not None else sys.stdout
    while True:
        sink.write(PROMPT)
        sink.flush()
        line = source.readline()
        if line == "":
            # EOF(파이프 입력 종료) — 프롬프트 뒤에 줄바꿈만 남기고 끝낸다.
            sink.write("\n")
            sink.flush()
            return 0
        lines, should_exit = execute(redis, line)
        for output_line in lines:
            sink.write(output_line + "\n")
        sink.flush()
        if should_exit:
            return 0


def main(argv=None):
    """진입점: REPL 실행. Ctrl+C 는 조용히 종료한다."""
    try:
        return run_repl(MiniRedis())
    except KeyboardInterrupt:
        sys.stdout.write("\n")
        return 0
