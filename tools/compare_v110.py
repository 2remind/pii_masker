"""검토하지 않은 결과가 v1.1.0과 같은지 확인합니다.

    python tools/compare_v110.py

xlsx·hwpx는 압축 안의 파일 이름·순서·바이트, PDF는 글자와 150dpi 쪽 그림을 비교합니다.
쪽 그림은 한 가지만 봐줍니다. v1.1.0은 같은 검은 사각형을 두 번 칠해 가장자리의 흐린 점이
더 진했으므로, 새 그림의 점이 65단계 이내로 밝아진 것은 같다고 봅니다.
같으면 `같음 84/84`와 종료 코드 0, 다르면 다른 파일과 부분을 적고 1로 끝납니다.
"""
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "v1.1.0"
SETS = ("corpus", "holdout", "holdout2")
EDGE = 65       # 덮은 비율 c 의 점은 한 번 칠하면 255(1-c), 두 번이면 255(1-c)² (차이 최대 64)
EXTENSIONS = (".xlsx", ".hwpx", ".pdf")


def run_set(code, folder, out, report):
    """(별도 프로세스) code 폴더의 코드로 folder 의 문서를 하나씩 처리합니다."""
    sys.path.insert(0, code)
    from core.model import Options
    from core.pipeline import process_files

    found = {}
    for name in sorted(os.listdir(folder)):
        if not name.lower().endswith(EXTENSIONS):
            continue
        results, _ = process_files([os.path.join(folder, name)], Options(), out)
        result = results[0]
        found[name] = {"status": result.status, "warnings": result.warnings,
                       "output": result.output}
    with open(report, "w", encoding="utf-8") as file:
        json.dump(found, file, ensure_ascii=False)


def zip_differences(old, new):
    with zipfile.ZipFile(old) as a, zipfile.ZipFile(new) as b:
        if a.namelist() != b.namelist():
            return ["항목 이름·순서"]
        return [name for name in a.namelist() if a.read(name) != b.read(name)]


def same_picture(old, new):
    """같거나, 달라진 점이 모두 조금 밝아진 것(겹쳐 칠하지 않은 가장자리)인지."""
    if old == new:
        return True
    return len(old) == len(new) and all(0 <= b - a <= EDGE for a, b in zip(old, new))


def pdf_differences(old, new):
    import pymupdf

    with pymupdf.open(old) as a, pymupdf.open(new) as b:
        if len(a) != len(b):
            return ["쪽 수"]
        found = []
        for number, (x, y) in enumerate(zip(a, b), 1):
            if x.get_text() != y.get_text():
                found.append(f"{number}쪽 글자")
            if not same_picture(x.get_pixmap(dpi=150).samples, y.get_pixmap(dpi=150).samples):
                found.append(f"{number}쪽 그림")
        return found


def differences(old, new):
    if (old["status"], old["warnings"]) != (new["status"], new["warnings"]):
        return ["상태·안내"]
    if bool(old["output"]) != bool(new["output"]):
        return ["결과 파일 유무"]
    if not old["output"]:
        return []
    if old["output"].lower().endswith(".pdf"):
        return pdf_differences(old["output"], new["output"])
    return zip_differences(old["output"], new["output"])


def main():
    with tempfile.TemporaryDirectory() as temporary:
        old_code = os.path.join(temporary, "old")
        archive = subprocess.run(["git", "-C", ROOT, "archive", "--format=zip", BASE],
                                 check=True, capture_output=True).stdout
        with zipfile.ZipFile(io.BytesIO(archive)) as file:
            file.extractall(old_code)

        runs = {}
        for label, code in (("old", old_code), ("new", ROOT)):
            for name in SETS:
                report = os.path.join(temporary, f"{label}_{name}.json")
                process = subprocess.Popen(
                    [sys.executable, os.path.abspath(__file__), "--run", code,
                     os.path.join(ROOT, "tests", "fixtures", name),
                     os.path.join(temporary, label, name), report])
                runs[label, name] = (process, report)

        reports = {}
        for key, (process, report) in runs.items():
            if process.wait() != 0:
                print(f"처리 실패: {key}")
                return 2
            with open(report, encoding="utf-8") as file:
                reports[key] = json.load(file)

        total = same = 0
        for name in SETS:
            old, new = reports["old", name], reports["new", name]
            for file_name in sorted(set(old) | set(new)):
                total += 1
                if file_name not in old or file_name not in new:
                    found = ["한쪽에만 있음"]
                else:
                    found = differences(old[file_name], new[file_name])
                if found:
                    print(f"다름 {name}/{file_name}: {', '.join(found)}")
                else:
                    same += 1
        print(f"같음 {same}/{total}")
        return 0 if same == total and total else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--run"]:
        run_set(*sys.argv[2:])
    else:
        sys.exit(main())
