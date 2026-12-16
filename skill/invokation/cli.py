"""Command line: `invokation ask`, `invokation transcript` and `invokation backends`."""

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

from invokation import backends, exchange, prompts, runner, transcript
from invokation.errors import EXIT_OK, EXIT_USAGE, InvokationError
from invokation.redact import redact

DEFAULT_TIMEOUT = 300
DEFAULT_BUDGET = 150_000
DEFAULT_BACKEND = "agy"
MAX_TURNS = 5  # B's replies in one exchange; the last one concludes
NO_MESSAGE = "(aucun message : vérifier la dernière réponse de A)"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="invokation", description="Faire intervenir une IA B.")
    sub = parser.add_subparsers(dest="command", required=True)

    ask = sub.add_parser("ask", help="Envoyer la conversation et un message à l'IA B.")
    ask.add_argument("--mode", required=True, choices=prompts.MODES)
    ask.add_argument(
        "--backend",
        default=os.environ.get("INVOKATION_BACKEND") or DEFAULT_BACKEND,
        help=f"Backend de B (défaut : $INVOKATION_BACKEND, sinon {DEFAULT_BACKEND}).",
    )
    ask.add_argument("--model", help="Modèle de B (défaut : celui du backend).")
    ask.add_argument("--read", action="store_true", help="B peut lire le dossier courant.")
    ask.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="En secondes.")
    source = ask.add_mutually_exclusive_group()
    source.add_argument("--transcript", help="Chemin d'une transcription .jsonl.")
    source.add_argument(
        "--context", help="Compte rendu de la conversation rédigé par A (hors Claude Code)."
    )
    ask.add_argument(
        "--budget", type=int, default=DEFAULT_BUDGET, help="Taille maximale de la transcription."
    )
    ask.add_argument("--summary", help="Résumé de A, utilisé si la transcription est trop longue.")
    ask.add_argument(
        "--continue", dest="continue_from", help="Fichier d'échange à poursuivre (dialogue)."
    )
    ask.add_argument(
        "--max-turns",
        type=int,
        default=MAX_TURNS,
        help=f"Nombre maximal de réponses de B dans l'échange (défaut {MAX_TURNS}).",
    )
    message = ask.add_mutually_exclusive_group()
    message.add_argument("--message", "-m", help="Message de A pour B.")
    message.add_argument("--message-file", help="Fichier qui contient le message de A.")

    show = sub.add_parser("transcript", help="Afficher ce qui serait envoyé à B (masqué).")
    show.add_argument("--transcript", help="Chemin d'une transcription .jsonl.")

    sub.add_parser("backends", help="Lister les backends et leur disponibilité.")
    return parser


def _read_text(path: str | None, what: str) -> str | None:
    if path is None:
        return None
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as err:
        raise InvokationError(EXIT_USAGE, f"{what} illisible : {err}") from err


def _message(args) -> str | None:
    if args.message_file:
        return _read_text(args.message_file, "message")
    return args.message


def _previous(args) -> exchange.Exchange | None:
    """The exchange to continue, checked against this call's mode and backend."""
    if not args.continue_from:
        return None
    previous = exchange.load(Path(args.continue_from))
    if (previous.mode, previous.backend) != (args.mode, args.backend):
        raise InvokationError(
            EXIT_USAGE,
            f"{previous.path} est un échange {previous.mode} avec {previous.backend} : "
            "--continue exige le même mode et le même backend",
        )
    if len(previous.b_turns) >= args.max_turns:
        raise InvokationError(
            EXIT_USAGE,
            f"l'échange est terminé : B a déjà eu {len(previous.b_turns)} tour(s), "
            f"plafond {args.max_turns} (--max-turns)",
        )
    return previous


def _context(args) -> str:
    """What B learns of the conversation: A's account (--context) or the session transcript."""
    if args.context is not None:
        if args.summary is not None:
            raise InvokationError(EXIT_USAGE, "--summary ne s'emploie pas avec --context")
        return transcript.account(_read_text(args.context, "compte rendu"), args.budget)
    summary = _read_text(args.summary, "résumé")
    parts = transcript.sections(transcript.locate(args.transcript))
    return transcript.fit(parts, args.budget, summary)


def _cmd_ask(args) -> int:
    if args.max_turns < 1:
        raise InvokationError(EXIT_USAGE, "--max-turns doit valoir au moins 1")
    message = _message(args)
    if not (message and message.strip()):
        if args.continue_from:
            raise InvokationError(
                EXIT_USAGE, "--continue exige un message de A (--message ou --message-file)"
            )
        if args.mode != "verify":
            raise InvokationError(
                EXIT_USAGE, f"le mode {args.mode} exige un message (--message ou --message-file)"
            )
    previous = _previous(args)
    available = backends.load()
    if args.backend not in available:
        known = ", ".join(sorted(available))
        raise InvokationError(EXIT_USAGE, f"backend inconnu : {args.backend} (connus : {known})")
    backend = available[args.backend]
    model = args.model or (previous and previous.model) or backend.default_model
    argv = backend.argv(model, args.read)
    context = _context(args)
    turn = len(previous.b_turns) + 1 if previous else 1
    history = previous.history() if previous else None
    prompt, masked = redact(
        prompts.build(args.mode, context, message, history, turn, args.max_turns)
    )
    stdin = backend.encode(prompt)
    if args.read:
        out = runner.run(argv, stdin, os.getcwd(), args.timeout)
    else:
        with tempfile.TemporaryDirectory(prefix="invokation-") as empty:
            out = runner.run(argv, stdin, empty, args.timeout)
    reply, ended = prompts.end_marker(backend.decode(out))
    record = previous or exchange.create(
        args.mode, backend.name, model, os.environ.get("CLAUDE_CODE_SESSION_ID") or "-"
    )
    record.add("A", redact(message)[0] if message else NO_MESSAGE).add("B", reply).save()
    print(
        f"[invokation] backend : {backend.name} · modèle : {model or '-'} · mode : {args.mode}"
        f" · {masked} secret(s) masqué(s) · tour {turn}/{args.max_turns}\n"
        f"[invokation] échange : {record.path}"
    )
    if ended:
        print(f"[invokation] B a mis fin au dialogue ({prompts.END_MARKER}).")
    print()
    sys.stdout.write(reply if reply.endswith("\n") else reply + "\n")
    return EXIT_OK


def _cmd_transcript(args) -> int:
    text, masked = redact(transcript.render(transcript.locate(args.transcript)))
    sys.stdout.write(text)
    print(f"invokation: {masked} secret(s) masqué(s)", file=sys.stderr)
    return EXIT_OK


def _cmd_backends(args) -> int:
    for backend in backends.load().values():
        status = "ok" if shutil.which(backend.command[0]) else "absent"
        print(f"{backend.name:<12} {status:<7} {' '.join(backend.command)}")
    return EXIT_OK


COMMANDS = {"ask": _cmd_ask, "transcript": _cmd_transcript, "backends": _cmd_backends}


def main(argv: list[str]) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:
        return EXIT_USAGE if exc.code else EXIT_OK
    try:
        return COMMANDS[args.command](args)
    except InvokationError as err:
        print(f"invokation: {err.message}", file=sys.stderr)
        return err.code
