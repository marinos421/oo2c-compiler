import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
TESTS_ROOT = Path(__file__).resolve().parent

TIMEOUT = 15


E2E_EXPECTED_OUTPUTS = {
    "inherited_return_self.oos": [
        5, 5
    ],
    "multiple_print_expressions.oos": [
        10, 20, 30, 30, 14, 20, 40
    ],
    "input_statement.oos": [
        10, 25, 35
    ],
    "return_self.oos": [
        15, 15
    ],
    "object_return.oos": [
        0, 25
    ],
    "object_parameters.oos": [
        0, 30, 50
    ],
    "composition.oos": [
        100, 150
    ],
    "diamond_inheritance.oos": [
        10, 120, 30, 40, 50, 50, 50
    ],
    "final_test.oos": [
        5, 10, 15, 20, 100, 0, 1, 2
    ],
    "main_declarations.oos": [
        10, 20, 11
    ],
    "main_variable_shadowing.oos": [
        20
    ],
    "multiple_inheritance.oos": [
        10, 20
    ],
    "shape.oos": [
        48, 16, 234, 234
    ],
}

E2E_INPUTS = {
    "input_statement.oos": "10\n25\n",
}


def run_command(command, input_data=""):
    return subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        input=input_data,
        timeout=TIMEOUT,
    )


def get_output(result):
    return result.stdout + result.stderr


def report(source_file, passed, details=""):
    relative_path = source_file.relative_to(
        PROJECT_ROOT
    )

    status = "PASS" if passed else "FAIL"

    print(f"[{status}] {relative_path}")

    if not passed and details:
        print(details.strip())

    return passed


def run_test(source_file, should_succeed):
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_source = Path(temp_dir) / source_file.name

            shutil.copy2(source_file, temp_source)

            result = run_command([
                sys.executable,
                str(PROJECT_ROOT / "main.py"),
                str(temp_source),
            ])

            output = get_output(result)

            generated_c = temp_source.with_suffix(".c")

            crashed = "Traceback" in output

            if should_succeed:
                passed = (
                    result.returncode == 0
                    and generated_c.exists()
                    and not crashed
                )
            else:
                expected_error = (
                    "Semantic error" in output
                    or "Analysis failed:" in output
                )

                passed = (
                    result.returncode == 1
                    and expected_error
                    and not generated_c.exists()
                    and not crashed
                )

            return report(
                source_file,
                passed,
                output
            )

    except (subprocess.TimeoutExpired, OSError) as error:
        return report(
            source_file,
            False,
            str(error)
        )


def run_e2e_test(source_file, expected_output):
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_source = Path(temp_dir) / source_file.name

            shutil.copy2(source_file, temp_source)

            c_file = temp_source.with_suffix(".c")
            executable = temp_source.with_suffix(".exe")

            # Step 1: Translate OOS to C.
            translation = run_command([
                sys.executable,
                str(PROJECT_ROOT / "main.py"),
                str(temp_source),
            ])

            if (
                translation.returncode != 0
                or not c_file.exists()
                or "Traceback" in get_output(translation)
            ):
                return report(
                    source_file,
                    False,
                    "OOS translation failed:\n"
                    + get_output(translation)
                )

            # Step 2: Compile generated C.
            compilation = run_command([
                "gcc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-pedantic-errors",
                str(c_file),
                "-o",
                str(executable),
            ])

            if compilation.returncode != 0:
                return report(
                    source_file,
                    False,
                    "GCC compilation failed:\n"
                    + get_output(compilation)
                )

            # Step 3: Execute program.
            input_data = E2E_INPUTS.get(
                source_file.name,
                ""
            )

            execution = run_command(
                [str(executable)],
                input_data=input_data
            )

            if execution.returncode != 0:
                return report(
                    source_file,
                    False,
                    "Program execution failed:\n"
                    + get_output(execution)
                )

            # Step 4: Compare output.
            actual = execution.stdout.strip().splitlines()

            expected = [
                str(value)
                for value in expected_output
            ]

            if actual != expected:
                return report(
                    source_file,
                    False,
                    f"Expected: {expected}\n"
                    f"Actual:   {actual}"
                )

            return report(source_file, True)

    except (subprocess.TimeoutExpired, OSError) as error:
        return report(
            source_file,
            False,
            str(error)
        )


def main():
    if shutil.which("gcc") is None:
        print("Error: GCC was not found in PATH.")
        return 1

    results = []

    print("\n=== VALID TESTS ===")

    for source_file in sorted(
        (TESTS_ROOT / "valid").glob("*.oos")
    ):
        results.append(
            run_test(source_file, True)
        )

    print("\n=== INVALID TESTS ===")

    for source_file in sorted(
        (TESTS_ROOT / "invalid").glob("*.oos")
    ):
        results.append(
            run_test(source_file, False)
        )

    print("\n=== END-TO-END TESTS ===")

    e2e_files = {
        source_file.name: source_file
        for source_file in
        (TESTS_ROOT / "e2e").glob("*.oos")
    }

    for name in sorted(
        set(e2e_files) | set(E2E_EXPECTED_OUTPUTS)
    ):
        source_file = TESTS_ROOT / "e2e" / name

        if name not in e2e_files:
            results.append(
                report(
                    source_file,
                    False,
                    "Missing E2E source file."
                )
            )
            continue

        if name not in E2E_EXPECTED_OUTPUTS:
            results.append(
                report(
                    source_file,
                    False,
                    "Missing expected output."
                )
            )
            continue

        results.append(
            run_e2e_test(
                source_file,
                E2E_EXPECTED_OUTPUTS[name]
            )
        )

    if not results:
        print("No test files found.")
        return 1

    passed_count = sum(results)
    total_count = len(results)
    failed_count = total_count - passed_count

    print("\n=== TEST SUMMARY ===")
    print(f"Total:  {total_count}")
    print(f"Passed: {passed_count}")
    print(f"Failed: {failed_count}")

    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())