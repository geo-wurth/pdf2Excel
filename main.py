"""Main entry point for CLI execution and Web UI launching."""
import argparse
import sys
from pathlib import Path
import uvicorn
from app.pipeline.processor import PdfQuestionProcessor

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def main():
    parser = argparse.ArgumentParser(
        description="Sistema de Conversão de PDF de Questões para Excel (.xlsx)"
    )
    parser.add_argument(
        "pdf_path",
        nargs="?",
        help="Caminho do arquivo PDF para processar via linha de comando.",
    )
    parser.add_argument(
        "--output",
        "-o",
        default=None,
        help="Caminho de saída para o arquivo Excel (.xlsx).",
    )
    parser.add_argument(
        "--report",
        "-r",
        default=None,
        help="Caminho base de saída para o relatório (.md e .json).",
    )
    parser.add_argument(
        "--ui",
        action="store_true",
        help="Inicia o servidor da interface web interativa.",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host para a interface web (padrão: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        "-p",
        type=int,
        default=8000,
        help="Porta para a interface web (padrão: 8000).",
    )

    args = parser.parse_args()

    # If --ui is requested or no PDF is supplied
    if args.ui or not args.pdf_path:
        if not args.ui and not args.pdf_path:
            print("Nenhum arquivo PDF especificado. Iniciando a interface web...")
        print(f"Iniciando interface web em http://{args.host}:{args.port}")
        uvicorn.run("app.ui.web_app:app", host=args.host, port=args.port, reload=False)
        return

    # CLI processing mode
    pdf_path = Path(args.pdf_path)
    if not pdf_path.exists():
        print(f"Erro: Arquivo '{pdf_path}' não encontrado.", file=sys.stderr)
        sys.exit(1)

    out_excel = args.output
    if not out_excel:
        out_excel = pdf_path.with_name(f"{pdf_path.stem}_questoes.xlsx")

    out_report = args.report
    if not out_report:
        out_report = pdf_path.with_name(f"{pdf_path.stem}_relatorio")

    print(f"Processando arquivo: {pdf_path.name}...")
    processor = PdfQuestionProcessor()

    def progress(step, total, msg):
        print(f"[{step}/{total}] {msg}")

    result = processor.process(
        source=str(pdf_path),
        filename=pdf_path.name,
        output_excel_path=out_excel,
        output_report_path=out_report,
        progress_callback=progress,
    )

    report = result["report"]
    print("\n" + "=" * 50)
    print("Processamento concluído com sucesso!")
    print(f"- Páginas processadas: {report.total_pages}")
    print(f"- Total de questões identificadas: {report.total_questions_detected}")
    print(f"- Total de questões exportadas: {report.total_questions_exported}")
    print(f"- Questões com inconsistências: {report.total_questions_problematic}")
    print(f"- Questões que atravessaram páginas: {len(report.questions_spanning_pages)}")
    print(f"- Arquivo Excel gerado: {out_excel}")
    print(f"- Relatório gerado: {out_report}.md e {out_report}.json")
    print("=" * 50)


if __name__ == "__main__":
    main()
