"""Compiled test script for Marker package.

Compiled at 2025-03-19 14:38:05.962993.
"""

# pylint: disable=broad-exception-caught, invalid-name
# pylint: disable=redefined-outer-name, too-many-lines

from abc import ABC, abstractmethod
from ast import (
    iter_child_nodes as ast_iter_child_nodes,
    parse as ast_parse,
    Import,
    ImportFrom,
)
from collections.abc import (
    Iterable,
    Collection,
    Sequence,
    Callable,
    Container,
    Iterator,
    Mapping,
)
from contextlib import contextmanager, redirect_stdout
from csv import DictWriter
from datetime import datetime
from decimal import Decimal, InvalidOperation as DecimalInvalidOperation
from fractions import Fraction
from functools import partial
from importlib import import_module
from importlib.util import module_from_spec, spec_from_file_location
from inspect import isfunction, Parameter, signature, isclass
from io import StringIO, TextIOWrapper
from logging import (
    INFO as LOG_INFO_LEVEL,
    FileHandler,
    Formatter,
    getLogger,
    StreamHandler,
)
from math import inf
from numbers import Real
from operator import eq
from os import fspath, PathLike
from os.path import abspath
from pathlib import Path
from string import printable
import sys
from textwrap import wrap, fill, indent
from traceback import TracebackException, format_exception
from types import ModuleType, FunctionType
from typing import Optional, Union, ClassVar
from unittest import TestSuite, skip, TextTestRunner, TextTestResult, TestCase
from warnings import catch_warnings, simplefilter
from numpydoc.validate import validate as numpydoc_validate
import pycodestyle


NUMPYDOC_ERRORS_TO_IGNORE: set = frozenset(
    {
        # No extended summary found
        "ES01",
        # # No examples section found
        "EX01",
        # Docstring text (summary) should start in the line immediately
        # after the opening quotes (not in the same line, or leaving a
        # blank line in between)
        "GL01",
        # Closing quotes should be placed in the line after the last text
        # in the docstring (do not close the quotes in the same line as the
        # text, or leave a blank line between the last text and the quotes)
        "GL02",
        # Double line break found; please use only one blank line to
        # separate sections or paragraphs, and do not leave blank lines at
        # the end of docstrings
        "GL03",
        # Tabs found at the start of line "{line_with_tabs}", please use
        # whitespace only
        "GLO5",
        # Sections are in the wrong order. Correct order is:
        # {correct_sections}
        "GL07",
        # Deprecation warning should precede extended summary
        "GL09",
        # reST directives {directives} must be followed by two colons
        "GL10",
        # The first line of the Returns section should contain only the
        # type, unless multiple values are being returned
        "RT02",
        # See Also section not found
        "SA01",
        # Missing period at end of description for See Also
        # "{reference_name}" reference
        "SA02",
        # Description should be capitalized for See Also "{reference_name}"
        # reference
        "SA03",
        # Missing description for See Also "{reference_name}" reference
        "SA04",
        # Summary must start with infinitive verb, not third person (e.g.
        # use "Generate" instead of "Generates")
        "SS05",
    }
)

PYCODESTYLE_ISSUES_TO_IGNORE: Container[str] = frozenset(
    {
        # Continuation line under-indented for visual indent
        "E128",
        # Visually indented line with same indent as next logical line
        "E129",
        # Continuation line unaligned for hanging indent
        "E131",
        # Unexpected spaces around keyword / parameter equals
        "E251",
        # At least two spaces before inline comment
        "E261",
        # Expected 1 blank line, found 0
        "E301",
        # Expected 2 blank lines, found 0
        "E302",
        # Too many blank lines (3)
        "E303",
        # Expected 2 blank lines after end of function or class
        "E305",
        # Multiple imports on one line
        "E401",
        # Do not assign a lambda expression, use a def
        "E731",
        # Trailing whitespace
        "W291",
        # No newline at end of file
        "W292",
        # Blank line contains whitespace
        "W293",
        # Blank line at end of file
        "W391",
    }
)


# marker.test.result.py
class MarkerTestResult(TextTestResult):
    """Abstract subclass with suppression of tracebacks.

    Parameters
    ----------
    manual_check : bool, default=False
        If True, test requires a manual check before passing.
    suppress_traceback : bool, default=True
        If True, traceback will not trace will suppress calls within test
        script from call stack.

    Attributes
    ----------
    manual_check : bool
    suppress_traceback : bool
    """

    def __init__(
        self,
        *p_args,
        manual_check: bool = False,
        suppress_traceback: bool = True,
        **k_args,
    ):
        super().__init__(*p_args, **k_args)
        self.manual_check = manual_check
        self.suppress_traceback = suppress_traceback

    def _exc_info_to_string(self, err, test):
        """Converts a sys.exc_info()-style tuple of values into a string.

        Notes
        -----
        Modified from unittest.TestResult._exc_info_to_string to include
        suppression of tracebacks.
        """
        exctype, value, tb = err
        tb = self._clean_tracebacks(exctype, value, tb, test)
        te = TracebackException(exctype, value, tb, capture_locals=self.tb_locals)

        # pylint: disable=invalid-name
        msgLines = list(te.format())

        if self.suppress_traceback:
            msgLines = msgLines[2 + self.manual_check :]

        if self.buffer:
            output = sys.stdout.getvalue()
            error = sys.stderr.getvalue()
            # pylint: disable=consider-using-f-string
            if output:
                if not output.endswith("\n"):
                    output += "\n"
                msgLines.append("\nStdout:\n%s" % output)
            if error:
                if not error.endswith("\n"):
                    error += "\n"
                msgLines.append("\nStderr:\n%s" % error)
        return "".join(msgLines)[:-1]


# marker.util.py
def common_mark_type(
    mark_types: Iterable[{int, float, Decimal, Fraction}],
) -> {int, float, Decimal, Fraction}:
    """Return strictest Real subclass for lossless conversion.

    Parameters
    ----------
    mark_types : Iterable[{int, float, Decimal, Fraction}]

    Returns
    -------
    {int, Decimal, float, Fraction}

    Notes
    -----
    Will return the supremum of all types accoording to the following order:
        int < float < Decimal < Fraction
    """
    types_order = (int, float, Decimal, Fraction)
    output_index = 0

    for real_type in mark_types:
        output_index = max(output_index, types_order.index(real_type))

    return types_order[output_index]


def import_from_path(name: str, path: PathLike) -> ModuleType:
    """Import module from path.

    Parameters
    ----------
    name : str
        Name of the imported module.
    path : PathLike
        Path to file to import as module.

    Raises
    ------
    FileNotFoundError
        If file_path does not exist.
    ImportError
        If file_path could not be imported.

    Returns
    -------
    module

    Notes
    -----
    Adapted from https://docs.python.org/3/library/importlib.html#importing-a-source-file-directly
    """
    if not Path(path).exists():
        raise FileNotFoundError(f"{path=} does not exist.")

    spec = spec_from_file_location(name, str(path))

    if spec is None:
        raise ImportError(f"{path=} cannot be imported.")

    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)

    return module


def parse_number_str(string: str) -> Real:
    """Losslessly convert string to strictest Real subtype.

    Parameters
    ----------
    string : str
        Should be numerical, "inf", or "-inf".

    Raises
    ------
    ValueError
        If string cannot be converted to a number.

    Returns
    -------
    {int, float, Decimal, Fraction}
    """
    # Check if string represents an infinite float
    try:
        output = float(string)

        if output in (-inf, inf):
            return output
    except ValueError:
        pass

    # Convert string to Reals, in Fraction > Decimal > float > int order
    try:
        output = Fraction(string)
    except ValueError as exception:
        raise ValueError(f"{string=} cannot be converted to a number.") from exception

    for real_type in (Decimal, float, int):
        # Check if new Real type gives rise to same output
        # Reassign if same, otherwise output
        try:
            new_output = real_type(string)
        except (DecimalInvalidOperation, ValueError):
            return output
        else:
            if output == new_output:
                output = new_output
            else:
                return output

    return output


def validate_path(path: Union[str, PathLike], exists: Optional[bool] = None) -> Path:
    """Check path is valid and convert to Path.

    Parameters
    ----------
    path : Union[str, PathLike]
    exists : bool or {None}, default=None
        If provided, indicates whether the file should exist or not.

    Raises
    ------
    ValueError
        If path is not printable.
        If path is a str and contains only whitespace characters.
        If exists is not None and does not match path.exists().

    Returns
    -------
    Path
    """
    if not (isinstance(exists, bool) or exists is None):
        raise TypeError(f"{exists=} should be a bool, if provided.")

    if isinstance(path, PathLike):
        path = fspath(path)

    path = Path(path)

    if isinstance(exists, bool) and path.exists() != exists:
        not_str = "" if exists else "not "
        raise ValueError(f"{path=} does {not_str}exist.")

    return path


def verify_strip(string: str) -> str:
    """Check string is printable and non-trivial, and return stripped version.

    Parameters
    ----------
    string : str
        Should be printable and contain a non-whitespace character.

    Raises
    ------
    ValueError
        If string is not printable.
        If string contains only whitespace characters.

    Returns
    -------
    str
        Stripped version of string.
    """
    if any(character not in printable for character in string):
        raise ValueError(f"{string=} should be printable.")

    stripped_string = string.strip()

    if not stripped_string:
        raise ValueError(f"{string=} only contains whitespace characters.")

    return stripped_string


# marker.test.template.py
class Template(ABC):
    """Abstract class for templates.

    Abstract properties
    -------------------
    realised
        Realised template.

    Attributes
    ----------
    When an attribute is attempted to be accessed and cannot be found, an
    AttributeTemplate will be returned. When realised, this returned object
    will give the corresponding attribute of the realised self.
    """

    @property
    @abstractmethod
    def realised(self):
        """Return realisation.

        Returns
        -------
        object
        """

    def __call__(self, *p_args, **k_args):
        return CallTemplate(self, *p_args, **k_args)

    def __getattr__(self, name):
        return AttributeTemplate(self, name)


class ObjectTemplate(Template):
    """Class for object Templates.

    Parameters
    ----------
    obj
        Object to be templated.

    Properties
    ----------
    realised
        Returns the templated object.
    """

    def __init__(self, obj):
        self.obj = obj

    def __repr__(self):
        return f"ObjectTemplate({repr(self.obj)})"

    @property
    def realised(self):
        return self.obj


class ModuleTemplate(Template):
    """Class for module Templates.

    Parameters
    ----------
    module_name : str
        Name of module to be templated.

    Properties
    ----------
    realised
        The imported module.
    """

    def __init__(self, module_name):
        self.module_name = module_name

    def __repr__(self):
        return f"ModuleTemplate({repr(self.module_name)})"

    @property
    def realised(self):
        return import_module(self.module_name)


class AttributeTemplate(Template):
    """Class for attributes of Templates.

    Parameters
    ----------
    obj, attribute_name
        Object and name of corresponding attribute which will be templated.
        Both can be Templates.

    Properties
    ----------
    realised
        The realised attribute of the object. If either obj or attribute_name
        are Templates, they will be realised before attribute access.
    """

    def __init__(self, obj, attribute_name):
        self.obj = obj
        self.attribute_name = attribute_name

    def __repr__(self):
        return f"AttributeTemplate({repr(self.obj)}, {repr(self.attribute_name)})"

    def __str__(self):
        return f"{self.obj}.{self.attribute_name}"

    @property
    def realised(self):
        obj = self.obj

        if isinstance(obj, Template):
            obj = obj.realised

        attribute_name = self.attribute_name

        if isinstance(attribute_name, Template):
            attribute_name = attribute_name.realised

        return getattr(obj, attribute_name)


class CallTemplate(Template):
    """Class for calls on Templates.

    Parameters
    ----------
    callable_
        Object to be called. Can be a Template.
    *p_args, **k_args
        Arguments for callable when realised. Positional arguments, and
        key/values of keyword arguments can be Templates.

    Attributes
    ----------
    p_args : tuple
    k_args : dict

    Properties
    ----------
    realised
        The realised call of the callable, using the realised arguments.
    """

    def __init__(self, callable_, *p_args, **k_args):
        self.callable_ = callable_
        self.p_args = p_args
        self.k_args = k_args

    def __repr__(self):
        argument_list = [repr(self.callable_)] + list(map(repr, self.p_args))

        for k_arg, value in self.k_args.items():
            argument_list.append(f"{k_arg}={repr(value)}")

        return "CallTemplate(" + ", ".join(argument_list) + ")"

    def __str__(self):
        argument_list = list(map(repr, self.p_args))

        for k_arg, value in self.k_args.items():
            argument_list.append(f"{k_arg}={repr(value)}")

        return f"{self.callable_}(" + ", ".join(argument_list) + ")"

    @property
    def realised(self):
        callable_ = self.callable_

        if isinstance(callable_, Template):
            callable_ = callable_.realised

        p_args = tuple(
            p_arg.realised if isinstance(p_arg, Template) else p_arg
            for p_arg in self.p_args
        )
        k_args = {
            (k_arg.realised if isinstance(k_arg, Template) else k_arg): (
                value.realised if isinstance(value, Template) else value
            )
            for k_arg, value in self.k_args.items()
        }

        return callable_(*p_args, **k_args)


# marker.test.case.report.py
def pycodestyle_report(
    issues: dict[str, dict[int, int]], *, ignore: Container = frozenset()
) -> str:
    """Creates custom pycodestyle report.

    Parameters
    ----------
    issues : dict[str, dict[int, int]]
        Keys are pycodestyle error/warning codes and values are
        dictionaries mapping line numbers to characters on those lines
        where the errors occur.
    ignore : Container, default=frozenset()
        Error codes to ignore.

    Returns
    -------
    str
        Pycodestyle report.
    """
    message = []
    messages_by_issue = {}

    for issue in issues:
        code = issue.split(" ", 1)[0]

        if code not in ignore:
            for line_number, char_numbers in issues[issue].items():
                plural = "s" if len(char_numbers) > 1 else ""

                messages_by_issue.setdefault(issue, []).append(
                    2 * cls.indent
                    + f"Line {line_number}; Character{plural} "
                    + ", ".join(char_numbers)
                )

    for issue in sorted(messages_by_issue):
        message.append(cls.indent + issue)
        message.extend(messages_by_issue[issue])

    return "\n".join(message)


def numpydoc_report(
    module_name: str,
    callable_name: str,
    *,
    errors_to_ignore: Container[str] = NUMPYDOC_ERRORS_TO_IGNORE,
    indent="  ",
) -> str:
    """Create numpydoc report for callable in a module.

    Parameters
    ----------
    module_name, callable_name : str
        Names for module and callable within module to be tested.
    errors_to_ignore : Container[str], default=NUMPYDOCERRORS_TO_IGNORE
        numpydoc error codes to ignore when reporting.
    indent : str, default = "  "
        Indentation to be used within the report.

    Returns
    -------
    str
        Report
    """
    # Run numpydoc_validate on module_name.callable_name
    with catch_warnings():
        simplefilter("ignore")
        numpydoc_errors = [
            list(error)
            for error in numpydoc_validate(f"{module_name}.{callable_name}")["errors"]
            if error[0] not in errors_to_ignore
        ]

    if numpydoc_errors:
        numpydoc_error_types = {error[0] for error in numpydoc_errors}

        if numpydoc_error_types == {"GL08"}:
            return "No docstring!"
        else:
            lines = [f"Docstring for {callable_name} has the following issues:"]

            for error in numpydoc_errors:
                if error[0] == "PR03":
                    error[1] = (
                        error[1]
                        .replace(". Actual:", ".\nActual:")
                        .replace(". Documented:", ".\nDocumented:")
                    )

                for i, line in enumerate(": ".join(error).splitlines()):
                    lines.extend(
                        wrap(
                            line,
                            initial_indent=(indent + 6 * " " if i else indent),
                            subsequent_indent=indent + 6 * " ",
                        )
                    )

            return "\n".join(lines)
    else:
        return "No issues found!"


# marker.test.case.base.py
class MarkerBaseTestCase(ABC, TestCase):
    """Abstract base test class for testing a Submission.

    Parameters
    ----------
    methodName : str
        Name of method to test.
    methodId : Optional[str], default=None
        Identifiable name for this instance. If not provided, methodName will
        be used instead.

    Class attributes
    ----------------
    error_log_path : Path
        Filepath for the error message log (CSV file).
    indent : str
        Used for indentation in error message reporting.
    longMessage : bool
        Determines whether long messages (including repr of objects used in
        assert methods) will be printed on failure in *addition* to any
        explicit message passed.
    show_print_output : bool
        Determines whether the messages printed by a submission are shown in
        in fail messages.
    test_log_path : Path
        Filepath for the test log.

    Instance attributes
    -------------------
    methodName : str, default="runTest"
        Name of the test method.
    methodId : Optional[str], default=None
        ID for the test method. If provided, this ID will be used instead of
        the methodName in fail messages.

    Properties
    ----------
    module : ModuleType
        Returns imported/reloaded submission as a module.
    submission_module_name : str
        Name of the submission module (submission_file_name with ".py" suffix
        removed).

    Abstract properties
    -------------------
    submission_file_name : str
        The filename for the submission. Should be in the same directory as the
        test script.
    """

    # Class attributes
    # region
    error_log_filepath: ClassVar[Union[PathLike, str]] = Path("Error log.csv")
    indent: ClassVar[str] = "  "
    longMessage: ClassVar[bool] = False
    show_print_output: ClassVar[bool] = False
    test_log_filename: ClassVar[Union[PathLike, str]] = Path("Test results.log")
    # endregion

    # Dunder methods
    # region
    def __init__(
        self,
        methodName: str = "runTest",
        methodId: Optional[str] = None,
        *,
        manual_check: bool = False,
        patches: Optional[dict[str, object]] = None,
    ) -> None:
        super().__init__(methodName)

        if methodId is None:
            methodId = methodName

        # pylint: disable=invalid-name
        self.methodId: str = verify_strip(methodId)
        self.manual_check = manual_check
        self.patches = {} if patches is None else patches
        self._module: Optional[ModuleType] = None
        self._redirected_stdout: StringIO = StringIO()

    def __str__(self) -> str:
        return self.methodId

    # endregion

    # Abstract properties
    # region
    @property
    @abstractmethod
    def submission_file_name(self) -> str:
        """Filename of submission.

        Returns
        -------
        str
        """

    # endregion

    # Properties
    # region
    @property
    def module(self) -> ModuleType:
        """Returns module after reimporting and applying patches.

        Returns
        -------
        ModuleType
        """
        if self.submission_module_name in sys.modules:
            del sys.modules[self.submission_module_name]

        module = import_module(self.submission_module_name)

        for name, value in self.patches.items():
            setattr(module, name, value)

        return module

    @property
    def module_template(self) -> AttributeTemplate:
        """Return submission module template.

        Returns
        -------
        AttributeTemplate
        """
        return ObjectTemplate(self).module

    @property
    def submission_module_name(self) -> str:
        """Module name corresponding to submission.

        Returns
        -------
        str
        """
        return self.submission_file_name.removesuffix(".py")

    # endregion

    # Setup and teardown methods
    # region
    def setUp(self) -> None:
        """Reset stdout redirect stream and begin redirecting."""
        self._redirected_stdout.seek(0)
        self._redirected_stdout.truncate(0)
        self.stdout_redirect = redirect_stdout(self._redirected_stdout)
        # pylint: disable=unnecessary-dunder-call
        self.stdout_redirect.__enter__()

    def tearDown(self) -> None:
        """Stop redirecting stdout."""
        self.stdout_redirect.__exit__(*sys.exc_info())

    # endregion

    # Testing methods
    # region
    def _callTestMethod(self, method: Callable) -> None:
        """Call test method with additional message for manual checks.

        Parameters
        ----------
        method : Callable
            Test method to be called.
        """
        self._outcome.result.manual_check: bool = False
        super()._callTestMethod(method)

        if self.manual_check:
            self._outcome.result.manual_check = True
            self.fail(("Test complete but requires manual check.",), {0})

    def fail(
        self,
        msg: Sequence[str],
        lines_to_wrap: Container[int] = frozenset(),
        *,
        width: int = 70,
    ) -> None:
        """Pretty print message within width limit.

        Parameters
        ----------
        msg : Sequence[str]
            Text to be printed. Each item will start on a new line.
        lines_to_wrap : Container[int]
            Indices of lines that should be wrapped.
        width : int, default=70
            Max width of lines in wrapped error message. Should be positive.

        Raises
        ------
        self.failureException
        """
        prefix = self.failureException.__name__ + ": "
        msg = [prefix + msg[0]] + list(msg[1:])

        for i, line in enumerate(msg):
            if i in lines_to_wrap:
                msg[i] = fill(line, width=width, replace_whitespace=False)

        msg = "\n".join(msg)[len(prefix) :]

        if self.show_print_output:
            msg += "\n\nThe following messages were printed by your code:\n" + indent(
                self.redirected_stdout.getvalue().strip(), self.indent
            )

        # Suppress "During handling of the above exception, another exception occurred:"
        # messages when testing error raising in submissions
        raise self.failureException(msg) from None

    def shortDescription(self) -> str:
        """Return evaluated docstring.

        Returns
        -------
        str
        """
        return getattr(self, self._testMethodName).__doc__.format(self=self)

    # endregion

    # Context managers
    # region
    @property
    @contextmanager
    def submission_file(self) -> Iterator[TextIOWrapper]:
        """Yields submission file object for reading.

        Yields
        ------
        TextIOWrapper
        """
        yield open(self.submission_file_name, encoding="utf-8")


# marker.test.suite.py
class MarkerTestSuite(TestSuite):
    """Class for test suites with dependencies.

    Parameters
    ----------
    test_data : dict
        Keys are names (str) for the tests and values are pairs (Sequence),
        whose first coordinate is a TestCase and second coordinate is a
        Container of test names. Keys will be stripped and should be printable.
        Stripped keys should be unique.

    Attributes
    ----------
    test_cases : dict
        Keys are stripped versions of test names and values are corresponding
        TestCases from test_data.
    dependencies : dict
        Keys are stripped versions of test names and values are corresponding
        Containers of test names.

    Raises
    ------
    TypeError
        If test_data is not a dict.
        If test_data contains a non-str key.
        If test_data contains a non-Sequence value.
        If test_data contains a value with non-TestCase first item.
        If test_data contains a value with non-Container second item.
    ValueError
        If test_data contains a key that is not printable or only has
        whitespace characters.
        If test_data contains non-unique keys after stripping.
        If test_data contains a value with length not equal to 2.
        If test_data has a missing dependency.
    """

    def __init__(self, test_data):
        if not isinstance(test_data, Sequence):
            raise TypeError(f"{test_data=} should be a Sequence.")

        self.test_cases = []
        test_ids = []
        self.dependencies = {}

        for pair in test_data:
            if not isinstance(pair, Sequence):
                raise TypeError(f"test_data contains a non-Sequence: {pair}.")
            if len(pair) != 2:
                raise ValueError(
                    f"test_data contains an item with length not equal to 2: {pair}"
                )

            test_case, test_dependencies = pair

            if not isinstance(test_case, MarkerBaseTestCase):
                raise TypeError(
                    "test_data contains a pair whose first-argument is not"
                    f"a MarkerBaseTestCase: {test_case}."
                )
            if test_case.methodId in test_ids:
                raise ValueError(
                    "test_data contains MarkerBaseTestCases with same testId: "
                    f"{test_case}, {self.test_cases[test_ids.index(test_case.methodId)]}."
                )

            if not isinstance(test_dependencies, Collection):
                raise ValueError(
                    "test_data contains a pair whose second argument is "
                    f"not a Collectionn: {test_dependencies}."
                )

            for test_id in test_dependencies:
                if test_id not in test_ids:
                    raise ValueError(
                        "test_data contains a test_case with inconsistent "
                        f"dependencies: {test_case}"
                    )

            self.test_cases.append(test_case)
            test_ids.append(test_case.methodId)
            self.dependencies.setdefault(test_case.methodId, set()).update(
                test_dependencies
            )

        super().__init__(self.test_cases)

    def __len__(self):
        return len(self.test_cases)

    def __getitem__(self, key):
        for test_case in self.test_cases:
            if test_case.methodId == key:
                return test_case

        raise KeyError(f"{key=} is not a valid test case id in {self=}.")

    @property
    def test_ids(self):
        for test_case in self.test_cases:
            yield test_case.methodId


# marker.test.case.module.py
class MarkerModuleTestCase(MarkerBaseTestCase):
    """Abstract test class for testing submission module.

    Parameters
    ----------
    methodName : str
        Name of method to test.
    methodId : Optional[str], default=None
        Identifiable name for this instance. If not provided, methodName will
        be used instead.

    Class attributes
    ----------------
    error_log_path : Path
        Filepath for the error message log (CSV file).
    indent : str
        Used for indentation in error message reporting.
    longMessage : bool
        Determines whether long messages (including repr of objects used in
        assert methods) will be printed on failure in *addition* to any
        explicit message passed.
    pycodestyle_issues_to_ignore : Container[str]
        Pycodestyle error/warning codes to ignore when reporting on a
        submission.
    show_print_output : bool
        Determines whether the messages printed by a submission are shown in
        in fail messages.
    test_log_path : Path
        Filepath for the test log.

    Instance attributes
    -------------------
    methodName : str, default="runTest"
        Name of the test method.
    methodId : Optional[str], default=None
        ID for the test method. If provided, this ID will be used instead of
        the methodName in fail messages.

    Properties
    ----------
    module : ModuleType
        Returns imported/reloaded submission as a module.
    submission_module_name : str
        Name of the imported submission module (submission_file_name with ".py"
        suffix removed).

    Abstract properties
    -------------------
    allowed_imports : Collection[str]
        Names of imports allowed in submissions.
    submission_file_name : str
        The filename for the submission. Should be in the same directory as the
        test script.
    """

    # Class attributes
    # region
    pycodestyle_issues_to_ignore = PYCODESTYLE_ISSUES_TO_IGNORE
    # endregion

    # Properties
    # region
    @property
    @abstractmethod
    def allowed_imports(self) -> Collection[str]:
        """Names of imports allowed in submissions.

        Returns
        -------
        Collection[str]
        """

    # endregion

    # Test methods
    # region
    def test_file_exists(self) -> None:
        """Test {self.submission_file_name} belongs to the same directory."""
        try:
            self.submission_file.__enter__()
        except (FileNotFoundError, IsADirectoryError):
            self.fail(
                (
                    f"Cannot find {self.submission_file_name} in this directory. "
                    "Please ensure your solution is placed within the same "
                    f"directory as {Path(__file__).name} and/or rename your "
                    f"solution file to {self.submission_file_name}.",
                ),
                {0},
            )

    def test_execution(self) -> None:
        """Test {self.submission_file_name} is executable."""
        execution_failed = False

        try:
            self.module
        # pylint: disable=broad-exception-caught
        except Exception as exception:
            execution_failed = True
            lines = format_exception(exception, exception, exception.__traceback__)
            n_lines = len(lines)
            i = 0
            search_string = abspath(self.submission_file_name).casefold()

            while i < n_lines:
                if search_string in lines[i].casefold():
                    break

                i += 1

        if execution_failed:
            self.fail(
                (
                    f"Cannot import {self.submission_file_name}. Please review the "
                    "error message below:",
                    *lines[i:],
                ),
                {0},
            )

    def test_imports(self) -> None:
        """Test imports in {self.submission_file_name}."""
        with self.submission_file as submission_file:
            submission_ast = ast_parse(
                submission_file.read(), self.submission_file_name
            )

        submission_imported_modules = set()

        for node in ast_iter_child_nodes(submission_ast):
            if isinstance(node, Import):
                submission_imported_modules.update(
                    child_node.name.split(".", 1)[0] for child_node in node.names
                )
            elif isinstance(node, ImportFrom):
                submission_imported_modules.add(node.module.split(".")[0])

        if not submission_imported_modules <= self.allowed_imports:
            self.fail(
                (
                    "Your file imported the following disallowed modules:",
                    self.indent
                    + ", ".join(
                        sorted(submission_imported_modules - self.allowed_imports)
                    )
                    + ".\n",
                    "Only the following modules can be imported:",
                    self.indent + ", ".join(sorted(self.allowed_imports)) + ".",
                ),
                {0, 2},
            )

    def test_pycodestyle(self) -> None:
        """Test {self.submission_file_name} for PEP 8 issues."""
        if pycodestyle is None:
            self.fail(("pycodestyle is not installed.",), {0})

        style_check_result = pycodestyle.StyleGuide().check_files(
            (self.submission_file_name,)
        )
        style_check_message = self._redirected_stdout.getvalue()
        lines = style_check_message.strip().split("\n")
        pycodestyle_issues = {}

        if style_check_message:
            for line in lines:
                _, line_number, char_number, (_, *issue) = line.split(":", 3)

                if issue[:4] in {"E303", "E501"}:
                    issue = issue[: issue.index(" (")]

                pycodestyle_issues.setdefault(issue, {}).setdefault(
                    line_number, []
                ).append(char_number)

        if not style_check_result.messages.keys() <= self.pycodestyle_issues_to_ignore:
            report = pycodestyle_report(
                pycodestyle_issues, ignore=self.pycodestyle_issues_to_ignore
            )
            self.fail(("Solution has the following PEP8 issues:", report), {0})


# marker.test.case.callable.py
class MarkerCallableTestCase(MarkerBaseTestCase):
    """Abstract class for testing a submission's callable.

    Parameters
    ----------
    methodName : str
        Name of method to test.
    methodId : Optional[str], default=None
        Identifiable name for this instance. If not provided, methodName will
        be used instead.

    Class attributes
    ----------------
    error_log_path : Path
        Filepath for the error message log (CSV file).
    indent : str
        Used for indentation in error message reporting.
    longMessage : bool
        Determines whether long messages (including repr of objects used in
        assert methods) will be printed on failure in *addition* to any
        explicit message passed.
    show_print_output : bool
        Determines whether the messages printed by a submission are shown in
        in fail messages.
    test_log_path : Path
        Filepath for the test log.

    Instance attributes
    -------------------
    methodName : str, default="runTest"
        Name of the test method.
    methodId : Optional[str], default=None
        ID for the test method. If provided, this ID will be used instead of
        the methodName in fail messages.

    Properties
    ----------
    module : ModuleType
        Returns imported/reloaded submission as a module.
    submission_module_name : str
        Name of the submission module (submission_file_name with ".py" suffix
        removed).

    Abstract properties
    -------------------
    submission_file_name : str
        The filename for the submission. Should be in the same directory as the
        test script.
    """

    # Class attributes
    # region
    compare_outputs: FunctionType = staticmethod(eq)
    check_output_format: Optional[FunctionType] = None
    numpydoc_errors_to_ignore: Container[str] = NUMPYDOC_ERRORS_TO_IGNORE
    show_print_with_output: bool = False
    # endregion

    # Properties
    # region
    @property
    @abstractmethod
    def callable_name(self) -> str:
        """Name of callable in submission.

        Returns
        -------
        str
        """

    @property
    def check_output_type(self) -> bool:
        """Check whether output types will be checked.

        Returns
        -------
        bool
        """
        return hasattr(self, "output_checker") or isinstance(
            self.expected_output_type, type
        )

    @property
    @abstractmethod
    def expected_signature(self):
        """Expected signature of callable in submission.

        Returns
        -------
        Signature
        """

    @property
    @abstractmethod
    def invalid_inputs(self):
        """Invalid inputs for callable.

        Returns
        -------
        Collection
        """

    # endregion

    # Output conversion
    # region
    @staticmethod
    def convert_output(output):
        return output

    # endregion

    # Test methods
    # region
    def test_numpydoc(self):
        """Test {self.callable_name} docstring."""
        self.module  # Reload module

        with catch_warnings():
            simplefilter("ignore")
            numpydoc_errors = [
                list(error)
                for error in numpydoc_validate(
                    f"{self.submission_module_name}.{self.callable_name}"
                )["errors"]
                if error[0] not in self.numpydoc_errors_to_ignore
            ]

        if numpydoc_errors:
            numpydoc_error_types = {error[0] for error in numpydoc_errors}

            if numpydoc_error_types == {"GL08"}:
                self.fail((f"{self.callable_name} has no docstring.",), {0})
            else:
                fail_messages = [
                    f"Docstring for {self.callable_name} has the following issues:"
                ]

                for error in numpydoc_errors:
                    if error[0] == "PR03":
                        error[1] = (
                            error[1]
                            .replace(". Actual:", ".\nActual:")
                            .replace(". Documented:", ".\nDocumented:")
                        )

                    for i, line in enumerate(": ".join(error).splitlines()):
                        fail_messages.extend(
                            wrap(
                                line,
                                initial_indent=(
                                    self.indent + 6 * " " if i else self.indent
                                ),
                                subsequent_indent=self.indent + 6 * " ",
                            )
                        )

                self.fail(fail_messages, {0})


# marker.test.runner.py
class MarkerTestRunner:
    """Class for running Marker tests.

    Parameters
    ----------
    log_path : str
        Path to test log file. Should be printable and contain a non-whitespace
        character.

    Instance attributes
    -------------------
    log_path : str
        Stripped version of parameter.
    """

    def __init__(self, log_path, show_print_output=False):
        if not isinstance(log_path, str):
            raise TypeError(f"{log_path=} should be a str.")

        self.log_path = log_path.strip()

        if not (self.log_path.isprintable() and self.log_path):
            raise ValueError(
                f"{log_path=} is not printable or contains only whitespace characters."
            )

        if not isinstance(show_print_output, bool):
            raise TypeError(f"{show_print_output=} should be a bool.")

        self.show_print_output = show_print_output

    def run(
        self,
        test_suite: MarkerTestSuite,
        patches: Optional[dict[str, object]] = None,
        *,
        print_results: bool = True,
        summary: bool = True,
        summary_message: Optional[str] = None,
        suppress_traceback: bool = True,
    ):
        """Run tests in order, skipping tests with failed dependencies.

        Parameters
        ----------
        test_suite : MarkerTestSuite
            Test suite to run. If an MarkerTestSuite, tests will be run in
            order (based on test_cases attribute), skipping over tests with
            failed dependencies.
        patches : Optional[dict[str, object]], default=None
            Patches to be applied when testing. Keys are attributes to be
            overridden in submission and values are the objects to be overwrite
            with.
        print_results : bool, default=True
            Indicates whether to print test results to screen.
        summary : bool, default=True
            Indicates whether to log a summary of the test results.
        summary_message : Union[str, NoneType], default=None
            Additional message to be included in the summary if not all tests
            are successful.

        Raises
        ------
        TypeError
            If test_suite is not an MarkerTestSuite.
            If print is not a bool.
        """

        test_results = {}
        stream = StringIO()
        summary_seperator = "~" * 70
        # pylint: disable=consider-using-f-string
        summary_header = "\n".join(
            (summary_seperator, "{:^70}".format("SUMMARY"), summary_seperator, "")
        )

        # Setup log
        logger = getLogger("Test log")
        logger.setLevel(LOG_INFO_LEVEL)
        formatter = Formatter("%(message)s")
        file_handler = FileHandler(self.log_path, "w", encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        failed_test_messages = {}
        skipped_test_dependencies = {}
        logger.info("Tests ran at %s\n\n", datetime.now())

        if print_results:
            stream_handler = StreamHandler()
            stream_handler.setFormatter(formatter)
            logger.addHandler(StreamHandler())

        for test_case in test_suite.test_cases:
            test_id = test_case.methodId
            dependencies = test_suite.dependencies[test_id]

            if unrun_dependencies := dependencies - test_results.keys():
                raise RuntimeError(
                    f"The following dependencies for {test_id} were not run: "
                    + ", ".join(unrun_dependencies)
                    + "."
                )

            if failed_dependencies := tuple(
                dependency
                for dependency in dependencies
                if test_results[dependency] != "successful"
            ):
                skip_reason = (
                    "Unsuccessful dependencies: "
                    + ", ".join(sorted(failed_dependencies))
                    + "."
                )
                # pylint: disable=protected-access
                setattr(
                    test_case,
                    test_case._testMethodName,
                    skip(skip_reason)(getattr(test_case, test_case._testMethodName)),
                )

            # Run test case
            test_case.show_print_output = self.show_print_output
            test_case.patches = {} if patches is None else patches
            text_test_runner = TextTestRunner(
                stream,
                resultclass=partial(
                    MarkerTestResult, suppress_traceback=suppress_traceback
                ),
                verbosity=2,
            )

            test_result = text_test_runner.run(test_case)

            if test_result.skipped:
                skipped_test_dependencies[test_id] = failed_dependencies
            elif not test_result.wasSuccessful():
                # Remove header and footer from unittest message
                failed_test_messages[test_id] = "\n".join(
                    stream.getvalue().split("\n")[3:-4]
                )

            stream.truncate(0)
            stream.seek(0)

            if failed_dependencies:
                test_results[test_id] = "skipped"
            else:
                test_results[test_id] = (
                    "successful" if test_result.wasSuccessful() else "unsuccessful"
                )

        test_results_by_status = {}

        for test_id, test_result in test_results.items():
            test_results_by_status.setdefault(test_result, []).append(test_id)

        messages = []

        if summary:
            logger.info(summary_header)

            if all(status == "successful" for status in test_results.values()):
                logger.info(f"All tests passed successfully!\n{summary_seperator}")
            else:
                for status in ("successful", "unsuccessful", "skipped"):
                    if status in test_results_by_status:
                        if status == "skipped":
                            test_result_messages = tuple(
                                f"  {test_id} (skipped due to "
                                + ", ".join(skipped_test_dependencies[test_id])
                                + "),"
                                for test_id in test_results_by_status[status]
                            )
                        else:
                            test_result_messages = tuple(
                                f"  {test_id},"
                                for test_id in test_results_by_status[status]
                            )

                        message = "\n".join(
                            (f"The following tests were {status}:",)
                            + test_result_messages
                        )
                        message = message[:-1] + "."
                        messages.append(message)

                if isinstance(summary_message, str):
                    messages.append("\n".join(wrap(summary_message, 70)))

                messages.append(
                    "See the messages below for further details on the failed tests."
                    f"\n\n{summary_seperator}"
                )

        for test_id in test_results_by_status.get("unsuccessful", ()):
            messages.append("\n\n" + failed_test_messages[test_id])

        message = "\n\n".join(messages)
        logger.info(message)

        # Tidy up log
        for handler in tuple(logger.handlers):
            handler.close()
            logger.removeHandler(handler)

        return test_results


# marker.test.case.function.py
class MarkerFunctionTestCase(MarkerCallableTestCase):
    """Abstract class for testing a function in a student's file.

    Class attributes
    ----------------
    expected_output_type : type or Template or {None}, default=None
        Type of the expected output. Used in test_function_output. If None,
        type will not be tested.
    error_message_log : str
        Filepath for the error message log (CSV file).
    indent : str
        Used for indentation of error message reporting.
    numpydoc_errors_to_ignore : str
        Contins the numpydoc error codes to ignore. Used in
        test_numpydoc.

    Abstract class attributes
    -------------------------
    callable_name : str
        The name of the function being tested in the student's file.
    expected_signature : dict
        This is an abstract attribute/property which specifies the expected
        function signature. The keys are parameters (str) and the values are
        dictionaries, which must contain a "keyword-only":bool item (specifying
        whether this parameter should be keyword-only), and an optional
        "default value" key whose value is the expected default item. This
        attribute is checked in test_function_signature. The insertion order
        for the non-keyword-only parameters also specifies the expected order
        of these parameters.
    inputs_and_outputs : Collection
        The (valid) inputs for testing the function. Should consist of (p_args,
        k_args, outputs) triples, where p_args is a Sequence of positional
        argumments, and k_args is a dictionary of keyword-argument:value pairs.
        Used by test_function_output.
    invalid_inputs : Collection
        The inputs for testing the function which should raise exceptions.
        Should consist of (p_args, k_args) pairs, where p_args is a Sequence of
        positional arguments, and k_args is a dictionary of
        keyword-argument:value pairs. Used by test_function_errors.
    submission_file_name : str
        The filename for the student's submission. Should be in the same directory
        as the test file.

    Properties
    ----------
    expected_output_type : type or Template or {None}, default=None
        Type of the expected output. Used in test_function_output. If None,
        type will not be tested.
    submission_module_name : str
        Name of the imported student module (submission_file_name with ".py"
        suffix removed).

    Examples
    --------
    To test the signature of
        def f(a, b=2, *, c, d="foo"):
            ...
    use:
        expected_signature = {
            "a": {"keyword-only": False},
            "b": {"keyword-only": False, "default value": 2},
            "c": {"keyword-only": True},
            "d": {"keyword-only": True, "default value": "foo"}
        }
    """

    # Properties
    # region
    @property
    @abstractmethod
    def inputs_and_outputs(self):
        """Inputs and corresponding outputs for submission.

        Returns
        -------
        Collection
        """

    # endregion

    # Test methods
    # region
    def test_function_exists(self):
        """Test {self.callable_name} belongs to {self.submission_file_name}."""
        if not hasattr(self.module, self.callable_name):
            self.fail(
                (
                    f"Cannot find {self.callable_name} function in "
                    f"{self.submission_file_name}. Check the spelling of your "
                    "function, including capitalisation.",
                ),
                {0},
            )

        student_function = getattr(self.module, self.callable_name)

        if not isfunction(student_function):
            self.fail(
                (
                    f"{self.callable_name} is not a function in "
                    f"{self.submission_file_name}:",
                    f"{self.indent}{self.callable_name}={student_function}.",
                ),
                {0, 1},
            )

    def test_function_signature(self):
        """Test {self.callable_name} signature."""
        student_signature = signature(getattr(self.module, self.callable_name))

        student_parameters = tuple(student_signature.parameters)
        expected_parameters = tuple(self.expected_signature)
        expected_keyword_only_parameters = set()
        expected_non_keyword_only_parameters = []

        for arg, data in self.expected_signature.items():
            if data["keyword-only"]:
                expected_keyword_only_parameters.add(arg)
            else:
                expected_non_keyword_only_parameters.append(arg)

        lines = []

        if missing_parameters := tuple(
            parameter
            for parameter in expected_parameters
            if parameter not in student_parameters
        ):
            lines.append(
                "The following parameters are not found in "
                f"{self.callable_name}. Check the spelling of these "
                "parameters:"
            )
            n_missing_parameters = len(missing_parameters)

            for i, missing_parameter in enumerate(missing_parameters):
                suffix = "." if i == n_missing_parameters - 1 else ","
                lines.append(self.indent + missing_parameter + suffix)

        if extra_parameters := tuple(
            parameter
            for parameter in student_parameters
            if parameter not in expected_parameters
        ):
            lines.append(
                "The following parameters are not expected to be defined in "
                f"{self.callable_name}. Check the spelling of these parameters"
                " and remove them if they are not specified in the assessment "
                "instructions:"
            )
            n_extra_parameters = len(extra_parameters)

            for i, extra_parameter in enumerate(extra_parameters):
                suffix = "." if i == n_extra_parameters - 1 else ","
                lines.append(self.indent + extra_parameter + suffix)

        if lines:
            self.fail(lines, set(range(len(lines))))

        student_keyword_only_parameters = set()
        student_non_keyword_only_parameters = []

        for arg, data in student_signature.parameters.items():
            if data.kind == Parameter.KEYWORD_ONLY:
                student_keyword_only_parameters.add(arg)
            else:
                student_non_keyword_only_parameters.append(arg)

        lines = []

        # Check keyword-only/non-keyword-only parameters
        if set(student_keyword_only_parameters) != expected_keyword_only_parameters:
            if (
                extra_keyword_only_parameters := student_keyword_only_parameters
                - expected_keyword_only_parameters
            ):
                lines.append("The following parameters should not be keyword-only:")
                n_extra_keyword_only_parameters = len(extra_keyword_only_parameters)

                for i, extra_keyword_only_parameter in enumerate(
                    extra_keyword_only_parameters
                ):
                    suffix = "." if i == n_extra_keyword_only_parameters - 1 else ","
                    lines.append(self.indent + extra_keyword_only_parameter + suffix)

                lines.append("\n")

            if (
                extra_non_keyword_only_parameters := expected_keyword_only_parameters
                - student_keyword_only_parameters
            ):
                lines.append("The folowing parameters should be keyword-only:")
                n_extra_non_keyword_only_parameters = len(
                    extra_non_keyword_only_parameters
                )

                for i, extra_non_keyword_only_parameter in enumerate(
                    extra_non_keyword_only_parameters
                ):
                    suffix = (
                        "." if i == n_extra_non_keyword_only_parameters - 1 else ","
                    )
                    lines.append(
                        self.indent + extra_non_keyword_only_parameter + suffix
                    )

                lines.append("\n")
        elif (
            student_non_keyword_only_parameters != expected_non_keyword_only_parameters
        ):
            lines.append(
                "The non-keyword-only parameters are in the incorrect order. "
                "Check the assignment instructions."
            )

        if lines:
            self.fail(lines, set(range(len(lines))))

        # Check default values
        parameter_default_errors = {"missing": [], "unexpected": [], "incorrect": []}

        for arg, data in self.expected_signature.items():
            if "default value" in data:
                if student_signature.parameters[arg].default == Parameter.empty:
                    parameter_default_errors["missing"].append(arg)
                else:
                    expected_default_value = data["default value"]

                    if isinstance(expected_default_value, Template):
                        expected_default_value = expected_default_value.realise

                    if (
                        student_signature.parameters[arg].default
                        != expected_default_value
                    ):
                        parameter_default_errors["incorrect"].append(
                            (arg, student_signature.parameters[arg].default)
                        )
            elif student_signature.parameters[arg].default != Parameter.empty:
                parameter_default_errors["unexpected"].append(arg)

        lines = []

        for error_type, args_data in parameter_default_errors.items():
            if args_data:
                if error_type == "incorrect":
                    lines.append(
                        "The following parameters have incorrect default values in"
                        f" {self.callable_name}:"
                    )
                    n_args = len(args_data)

                    for i, (arg, student_default) in enumerate(args_data):
                        suffix = "." if i == n_args - 1 else ","
                        lines.append(
                            self.indent + arg + f" (default={student_default})" + suffix
                        )

                    lines.append("\n")
                else:
                    lines.append(
                        f"The following parameters have {error_type} default "
                        f"values in {self.callable_name}:"
                    )
                    n_args = len(args_data)

                    for i, arg in enumerate(args_data):
                        suffix = "." if i == n_args - 1 else ","
                        lines.append(self.indent + arg + suffix)

                    lines.append("\n")

        if lines:
            self.fail(lines[:-1], set(range(len(lines) - 1)))

    def test_function_output(self):
        """Test {self.callable_name} output."""
        student_solution = getattr(self.module, self.callable_name)
        call_failed = False

        for p_args, k_args, expected_outputs, side_effects in self.inputs_and_outputs:
            p_args = tuple(
                p_arg.realised if isinstance(p_arg, Template) else p_arg
                for p_arg in p_args
            )
            k_args = {
                (k_arg.realised if isinstance(k_arg, Template) else k_arg): (
                    value.realised if isinstance(value, Template) else value
                )
                for k_arg, value in k_args.items()
            }

            expected_outputs = tuple(
                (
                    expected_output.realise
                    if isinstance(expected_output, Template)
                    else expected_output
                )
                for expected_output in expected_outputs
            )

            side_effects = {
                (key.realise if isinstance(key, Template) else key): (
                    value.realise if isinstance(value, Template) else value
                )
                for key, value in side_effects.items()
            }
            side_effects["file writes"] = tuple(
                map(Path, side_effects.get("file writes", ()))
            )

            if "file writes" in side_effects:
                side_effects["file writes"] = tuple(
                    Path(path) for path in side_effects["file writes"]
                )

            arguments = list(map(repr, p_args)) + [
                f"{arg}={repr(value)}" for arg, value in k_args.items()
            ]
            call_string = (
                f"{self.indent}{self.callable_name}(" + ", ".join(arguments) + ")"
            )

            file_write_mtimes = {}

            for path in side_effects.get("file writes", ()):
                file_write_mtimes[path] = (
                    path.stat().st_mtime if path.exists() else None
                )

            try:
                student_output = student_solution(*p_args, **k_args)
            # pylint: disable=broad-exception-caught
            except Exception as exception:
                call_failed = True
                lines = format_exception(exception, exception, exception.__traceback__)
                n_lines = len(lines)
                i = 0
                search_string = abspath(self.submission_file_name).casefold()

                while i < n_lines:
                    if search_string in lines[i].casefold():
                        break

                    i += 1

            if call_failed:
                self.fail(
                    (
                        f"{self.callable_name} failed for the following call:",
                        call_string,
                        "\nSee the error message below for more information:",
                        "".join(lines[i:]),
                    ),
                    {0, 2},
                )

            if hasattr(self, "output_converter"):
                student_output = self.output_converter(student_output)

            if student_output is None and None not in expected_outputs:
                fail_messages = [
                    f"{self.callable_name} does not return a value for the "
                    "following call:",
                    call_string,
                ]

                if self.redirected_stdout.getvalue():
                    fail_messages.extend(
                        [
                            "\nThe following messages were printed by your code:",
                            indent(
                                self.redirected_stdout.getvalue().strip(), self.indent
                            ),
                        ]
                    )

                self.fail(fail_messages, {0, 2})

            if self.check_output:
                if self.check_output_type:
                    if hasattr(self, "output_checker"):
                        type_check = self.output_checker(student_output)
                    elif isinstance(self.expected_output_type, type):
                        type_check = isinstance(
                            student_output, self.expected_output_type
                        )
                    else:
                        raise ValueError(
                            f"self.output_checker should be defined or "
                            f"{self.expected_output_type} should be a type"
                        )

                    if not type_check:
                        self.fail(
                            (
                                f"{self.callable_name} does not return the "
                                "expected type for the following call:",
                                f"{call_string} == {student_output}",
                            ),
                            {0},
                        )

                if not any(
                    self.compare_outputs(student_output, expected_output)
                    for expected_output in expected_outputs
                ):
                    fail_messages = (
                        f"{self.callable_name} output is not close to the "
                        "correct values for the following call:",
                        f"{call_string} == {student_output}\n",
                        "Expected outputs are "
                        + ", ".join(map(str, expected_outputs))
                        + ".",
                    )

                    if self.show_print_with_output and self.redirected_stdout:
                        fail_messages += (
                            "\nThe following messages were printed by your code:",
                            indent(
                                self.redirected_stdout.getvalue().strip(), self.indent
                            ),
                        )

                    self.fail(fail_messages, {0})

            if "file writes" in side_effects:
                for path in side_effects["file writes"]:
                    if (
                        not path.exists()
                        or path.stat().st_mtime == file_write_mtimes[path]
                    ):
                        self.fail(
                            (
                                f"The file {repr(str(path))} was not written to for the"
                                " following call:",
                                call_string,
                            ),
                            {0},
                        )

    def test_function_errors(self):
        """Test {self.callable_name} raises errors for invalid inputs."""
        student_solution = getattr(self.module, self.callable_name)
        error_log_data = []

        try:
            for p_args, k_args, error_reason, invalid_errors in self.invalid_inputs:
                p_args = tuple(
                    p_arg.realised if isinstance(p_arg, Template) else p_arg
                    for p_arg in p_args
                )
                k_args = {
                    (k_arg.realised if isinstance(k_arg, Template) else k_arg): (
                        value.realised if isinstance(value, Template) else value
                    )
                    for k_arg, value in k_args.items()
                }
                arguments = list(map(repr, p_args)) + [
                    f"{arg}={repr(value)}" for arg, value in k_args.items()
                ]
                call_string = f"{self.callable_name}(" + ", ".join(arguments) + ")"

                try:
                    student_solution(*p_args, **k_args)
                # pylint: disable=broad-exception-caught
                except Exception as exception:
                    error_log_data.append(
                        {
                            "Function call": call_string,
                            "Exception raised": repr(exception),
                            "Reason for expected error": error_reason,
                        }
                    )

                    for invalid_error, invalid_error_reason in invalid_errors.items():
                        if (exception.__class__, exception.args) == (
                            invalid_error.__class__,
                            invalid_error.args,
                        ):
                            self.fail(
                                (
                                    "The error",
                                    f"{self.indent}{repr(exception)}",
                                    "was raised for the following function call:",
                                    f"{self.indent}{call_string}",
                                    invalid_error_reason,
                                ),
                                {0, 2, 4},
                            )
                else:
                    self.fail(
                        (
                            "No error was raised for the following function call:",
                            f"{self.indent}{call_string}",
                            f"An error should have been raised when {error_reason}.",
                        ),
                        {0, 2},
                    )
        finally:
            with open(
                self.error_log_filepath, "w", encoding="utf-8", newline=""
            ) as error_log_file:
                error_log_writer = DictWriter(
                    error_log_file,
                    ("Function call", "Exception raised", "Reason for expected error"),
                )
                error_log_writer.writeheader()

                for row in error_log_data:
                    error_log_writer.writerow(row)


# marker.test.case.method.py
class MarkerMethodTestCase(MarkerCallableTestCase):
    """Abstract class for testing method in a student's file.

    Class attributes
    ----------------
    check_decoration : bool
        Indicates whether method decoration should be check.
    error_message_log : str
        Filepath for the error message log (CSV file).
    expected_decoration : {classmethod, staticmethod, None}
        Expected decoration of method. None indicates no decoration.
    indent : str
        Used for indentation of error message reporting.
    numpydoc_errors_to_ignore : str
        Contins the numpydoc error codes to ignore. Used in
        test_numpydoc.

    Abstract class attributes
    -------------------------
    callable_name : str
        The qualified name (class_name.method_name) of the method being tested
        in the student's file.
    expected_signature : dict
        This is an abstract attribute/property which specifies the expected
        signatures for this class' methods (including __init__). The keys are
        method names (str) and valueus are dictionary whose keys are the
        parameters (str) for this method (excluding self) and the values are
        dictionaries, which must contain a "keyword-only":bool item (specifying
        whether this parameter should be keyword-only), and an optional
        "default value" key whose value is the expected default item. This
        attribute is checked in test_function_signature. The insertion order
        for the non-keyword-only parameters also specifies the expected order
        of these parameters.
    inputs_and_outputs : Collection
        The (valid) inputs for testing the method. Should consist of
        (init_p_args, init_k_args, method_p_args, method_k_args, outputs)
        quintiles, where init_p_args, method_p_args are Sequences of positional
        argumments for the class' __init__ and method respectively,
        init_k_args, method_k_args are dictionary of keyword-argument:value
        pairs for __init__ and method respectively, and output is the expected
        output of the function. Used by test_method_output.
    invalid_inputs : dict
        The keys are method names (str) and valuese are the inputs for testing
        the method which should raise exceptions, which should consist of
        (p_args, k_args) pairs, where p_args is a Sequence of positional
        arguments, and k_args is a dictionary of keyword-argument:value pairs.
        Used by test_method_errors.
    submission_file_name : str
        The filename for the student's submission. Should be in the same directory
        as the test file.

    Properties
    ----------
    check_output_type : bool
        Equal to expected_output_type is not None.
    class_name : str
        Substring of callable_name before period.
    method_name : str
        Substring of callable_name after period.
    submission_module_name : str
        Name of the imported student module (submission_file_name with ".py" suffix
        removed).

    Examples
    --------
    To test the signature of
        class C:
            def __init__(self, a, b=2, *, c, d="foo"):
                ...
    use:
        expected_signature = {
            "a": {"keyword-only": False},
            "b": {"keyword-only": False, "default value": 2},
            "c": {"keyword-only": True},
            "d": {"keyword-only": True, "default value": "foo"}
        }
    """

    # Class attributes
    # region
    check_decoration = True
    expected_decoration = None
    # endregion

    # Properties
    # region
    @property
    def class_name(self):
        """Name of class in submission.

        Returns
        -------
        str
        """
        return self.callable_name.split(".", 1)[0]

    @property
    @abstractmethod
    def inputs_and_outputs(self):
        """Inputs and corresponding outputs for submission.

        Returns
        -------
        Collection
        """

    @property
    def method_name(self):
        """Name of method in submission.

        Returns
        -------
        str
        """
        return self.callable_name.split(".", 1)[1]

    # endregion

    # Test methods
    # region
    def test_method_exists(self):
        """Test {self.method_name} is a method in {self.class_name}."""
        if hasattr(self.module, self.class_name):
            student_class = getattr(self.module, self.class_name)

            if hasattr(student_class, self.method_name):
                student_method = getattr(student_class, self.method_name)
            else:
                self.fail(
                    (
                        f"Cannot find {self.method_name} method in "
                        f"{self.submission_module_name}.{self.class_name}. Check "
                        "the spelling of your method, including "
                        "capitalisation."
                    ),
                    {0},
                )
        else:
            self.fail(
                (
                    f"Cannot find {self.class_name} class in "
                    f"{self.submission_file_name}. Check the spelling of your class,"
                    " including capitalisation.",
                ),
                {0},
            )

        if not isfunction(student_method):  # pylint: disable=E0601
            self.fail(
                (
                    f"{self.method_name} is not a method in "
                    f"{self.class_name} in {self.submission_file_name}:",
                    f"{self.indent}{self.method_name}={student_method}.",
                ),
                {0, 1},
            )

    def test_method_signature(self):
        """Test {self.callable_name} signature."""
        student_signature = signature(getattr(self.module, self.callable_name))

        student_parameters = set(student_signature.parameters)
        expected_parameters = set(self.expected_signature)
        expected_keyword_only_parameters = set()
        expected_non_keyword_only_parameters = []

        for arg, data in self.expected_signature.items():
            if data["keyword-only"]:
                expected_keyword_only_parameters.add(arg)
            else:
                expected_non_keyword_only_parameters.append(arg)

        lines = []

        if missing_parameters := expected_parameters - student_parameters:
            lines.append(
                "The following parameters are not found in "
                f"{self.callable_name}.__init__. Check the spelling of these "
                "parameters:"
            )
            n_missing_parameters = len(missing_parameters)

            for i, missing_parameter in enumerate(missing_parameters):
                suffix = "." if i == n_missing_parameters - 1 else ","
                lines.append(self.indent + missing_parameter + suffix)

        if extra_parameters := student_parameters - expected_parameters:
            lines.append(
                "The following parameters are not expected to be defined in "
                f"{self.callable_name}. Check the spelling of these parameters"
                " and remove them if they are not specified in the assessment "
                "instructions:"
            )
            n_extra_parameters = len(extra_parameters)

            for i, extra_parameter in enumerate(extra_parameters):
                suffix = "." if i == n_extra_parameters - 1 else ","
                lines.append(self.indent + extra_parameter + suffix)

        if lines:
            self.fail(lines, set(range(len(lines))))

        student_keyword_only_parameters = set()
        student_non_keyword_only_parameters = []

        for arg, data in student_signature.parameters.items():
            if data.kind == Parameter.KEYWORD_ONLY:
                student_keyword_only_parameters.add(arg)
            else:
                student_non_keyword_only_parameters.append(arg)

        lines = []

        # Check keyword-only/non-keyword-only parameters
        if set(student_keyword_only_parameters) != expected_keyword_only_parameters:
            if (
                extra_keyword_only_parameters := student_keyword_only_parameters
                - expected_keyword_only_parameters
            ):
                lines.append("The following parameters should not be keyword-only:")
                n_extra_keyword_only_parameters = len(extra_keyword_only_parameters)

                for i, extra_keyword_only_parameter in enumerate(
                    extra_keyword_only_parameters
                ):
                    suffix = "." if i == n_extra_keyword_only_parameters - 1 else ","
                    lines.append(self.indent + extra_keyword_only_parameter + suffix)

                lines.append("\n")

            if (
                extra_non_keyword_only_parameters := expected_keyword_only_parameters
                - student_keyword_only_parameters
            ):
                lines.append("The following parameters should be keyword-only:")
                n_extra_non_keyword_only_parameters = len(
                    extra_non_keyword_only_parameters
                )

                for i, extra_non_keyword_only_parameter in enumerate(
                    extra_non_keyword_only_parameters
                ):
                    suffix = (
                        "." if i == n_extra_non_keyword_only_parameters - 1 else ","
                    )
                    lines.append(
                        self.indent + extra_non_keyword_only_parameter + suffix
                    )

                lines.append("\n")
        elif (
            student_non_keyword_only_parameters != expected_non_keyword_only_parameters
        ):
            lines.append(
                "The non-keyword-only parameters are in the incorrect order. "
                "Check the assignment instructions."
            )

        if lines:
            self.fail(lines, set(range(len(lines))))

        # Check default values
        parameter_default_errors = {"missing": [], "unexpected": [], "incorrect": []}

        for arg, data in self.expected_signature.items():
            if "default value" in data:
                if student_signature.parameters[arg].default == Parameter.empty:
                    parameter_default_errors["missing"].append(arg)
                else:
                    expected_default_value = data["default value"]

                    if isinstance(expected_default_value, Template):
                        expected_default_value = expected_default_value.realise

                    if (
                        student_signature.parameters[arg].default
                        != expected_default_value
                    ):
                        parameter_default_errors["incorrect"].append(
                            (arg, student_signature.parameters[arg].default)
                        )
            elif student_signature.parameters[arg].default != Parameter.empty:
                parameter_default_errors["unexpected"].append(arg)

        lines = []

        for error_type, args_data in parameter_default_errors.items():
            if args_data:
                if error_type == "incorrect":
                    lines.append(
                        "The following parameters have incorrect default values in"
                        f" {self.callable_name}.__init__:"
                    )
                    n_args = len(args_data)

                    for i, (arg, student_default) in enumerate(args_data):
                        suffix = "." if i == n_args - 1 else ","
                        lines.append(
                            self.indent + arg + f" (default={student_default})" + suffix
                        )

                    lines.append("\n")
                else:
                    lines.append(
                        f"The following parameters have {error_type} default "
                        f"values in {self.callable_name}.__init__:"
                    )
                    n_args = len(args_data)

                    for i, arg in enumerate(args_data):
                        suffix = "." if i == n_args - 1 else ","
                        lines.append(self.indent + arg + suffix)

                    lines.append("\n")

        if lines:
            self.fail(lines[:-1], set(range(len(lines) - 1)))

    def test_method_output(self):
        """Test {self.callable_name} outputs."""
        call_failed = False
        expected_output_type = (
            self.expected_output_type.realised
            if isinstance(self.expected_output_type, Template)
            else self.expected_output_type
        )

        for (
            init_p_args,
            init_k_args,
            method_p_args,
            method_k_args,
            expected_outputs,
        ) in self.inputs_and_outputs:
            init_p_args = tuple(
                init_p_arg.realised if isinstance(init_p_arg, Template) else init_p_arg
                for init_p_arg in init_p_args
            )
            init_k_args = {
                (
                    init_k_arg.realised
                    if isinstance(init_k_arg, Template)
                    else init_k_arg
                ): (value.realised if isinstance(value, Template) else value)
                for init_k_arg, value in init_k_args.items()
            }
            method_p_args = tuple(
                (
                    method_p_arg.realised
                    if isinstance(method_p_arg, Template)
                    else method_p_arg
                )
                for method_p_arg in method_p_args
            )
            method_k_args = {
                (
                    method_k_arg.realised
                    if isinstance(method_k_arg, Template)
                    else method_k_arg
                ): (value.realised if isinstance(value, Template) else value)
                for method_k_arg, value in method_k_args.items()
            }

            expected_outputs = tuple(
                (
                    expected_output.realised
                    if isinstance(expected_output, Template)
                    else expected_output
                )
                for expected_output in expected_outputs
            )

            init_arguments = list(map(repr, init_p_args)) + [
                f"{init_k_arg}={repr(value)}"
                for init_k_arg, value in init_k_args.items()
            ]
            method_arguments = list(map(repr, method_p_args)) + [
                f"{method_k_arg}={repr(value)}"
                for method_k_arg, value in method_k_args.items()
            ]
            call_string = (
                f"{self.indent}{self.class_name}("
                + ", ".join(init_arguments)
                + f").{self.method_name}("
                + ", ".join(method_arguments)
                + ")"
            )

            try:
                student_class = getattr(self.module, self.class_name)
                student_instance = student_class(*init_p_args, **init_k_args)
                student_method = getattr(student_instance, self.method_name)
                student_original_output = student_method(
                    *method_p_args, **method_k_args
                )
                student_output = student_original_output
            # pylint: disable=broad-exception-caught
            except Exception as exception:
                call_failed = True
                lines = format_exception(exception, exception, exception.__traceback__)
                n_lines = len(lines)
                i = 0
                search_string = abspath(self.submission_file_name).casefold()

                while i < n_lines:
                    if search_string in lines[i].casefold():
                        break

                    i += 1

            if call_failed:
                self.fail(
                    (
                        f"{self.callable_name} failed for the following call:",
                        call_string,
                        "\nSee the error message below for more information:",
                        "".join(lines[i:]),
                    ),
                    {0, 2},
                )

            if hasattr(self, "output_converter"):
                student_output = self.output_converter(student_output)

            if student_output is None and None not in expected_outputs:
                fail_messages = [
                    f"{self.callable_name} does not return a value for the "
                    "following call:",
                    call_string,
                ]

                if self._redirected_stdout.getvalue():
                    fail_messages.extend(
                        [
                            "\nThe following messages were printed by your code:",
                            indent(
                                self._redirected_stdout.getvalue().strip(), self.indent
                            ),
                        ]
                    )

                self.fail(fail_messages, {0, 2})

            if self.check_output_type:
                if hasattr(self, "output_checker"):
                    type_check = self.output_checker(student_output)
                elif isinstance(self.expected_output_type, type):
                    type_check = isinstance(student_output, self.expected_output_type)
                else:
                    raise ValueError(
                        f"self.output_checker should be defined or "
                        f"{self.expected_output_type} should be a type"
                    )

                if not type_check:
                    self.fail(
                        (
                            f"{self.callable_name} does not return the "
                            "expected type for the following call:",
                            f"{call_string} == {student_original_output}",
                        ),
                        {0},
                    )

            if not any(
                self.compare_outputs(student_output, expected_output)
                for expected_output in expected_outputs
            ):
                fail_messages = (
                    f"{self.callable_name} output is not close to the "
                    "correct values for the following call:",
                    f"{call_string} == {student_original_output}\n",
                    "Expected outputs are "
                    + ", ".join(map(str, expected_outputs))
                    + ".",
                )

                if self.show_print_with_output and (
                    print_messages := self._redirected_stdout.getvalue()
                ):
                    fail_messages += (
                        "\nThe following messages were printed by your code:",
                        indent(print_messages.strip(), self.indent),
                    )

                self.fail(fail_messages, {0})

    def test_method_errors(self):
        """Test {self.callable_name} raises errors for invalid inputs."""
        student_solution = getattr(self.module, self.callable_name)
        error_log_data = []

        for (
            init_p_args,
            init_k_args,
            method_p_args,
            method_k_args,
            reason,
        ) in self.invalid_inputs:
            init_p_args = tuple(
                init_p_arg.realised if isinstance(init_p_arg, Template) else init_p_arg
                for init_p_arg in init_p_args
            )
            init_k_args = {
                (
                    init_k_arg.realised
                    if isinstance(init_k_arg, Template)
                    else init_k_arg
                ): (value.realised if isinstance(value, Template) else value)
                for init_k_arg, value in init_k_args.items()
            }
            method_p_args = tuple(
                (
                    method_p_arg.realised
                    if isinstance(method_p_arg, Template)
                    else method_p_arg
                )
                for method_p_arg in method_p_args
            )
            method_k_args = {
                (
                    method_k_arg.realised
                    if isinstance(method_k_arg, Template)
                    else method_k_arg
                ): (value.realised if isinstance(value, Template) else value)
                for method_k_arg, value in method_k_args.items()
            }
            init_arguments = list(map(repr, init_p_args)) + [
                f"{arg}={repr(value)}" for arg, value in init_k_args.items()
            ]
            method_arguments = list(map(repr, method_p_args)) + [
                f"{arg}={repr(value)}" for arg, value in method_k_args.items()
            ]
            call_string = (
                f"{self.indent}{self.class_name}("
                + ", ".join(init_arguments)
                + f").{self.method_name}("
                + ", ".join(method_arguments)
                + ")"
            )

            try:
                student_class = getattr(student_solution, self.class_name)
                student_instance = student_class(*init_p_args, **init_k_args)
                student_method = getattr(student_instance, self.method_name)
                student_method(*method_p_args, **method_k_args)
            # pylint: disable=broad-exception-caught
            except Exception as exception:
                error_log_data.append(
                    {
                        "Method call": call_string,
                        "Exception raised": exception,
                        "Reason for error": reason,
                    }
                )
            else:
                self.fail(
                    (
                        "No error was raised for the following method call:",
                        call_string,
                        f"An error should have been raised when {reason}.",
                    ),
                    {0, 2},
                )

        with open(
            self.error_log_filepath, "w", encoding="utf-8", newline=""
        ) as error_log_file:
            error_log_writer = DictWriter(
                error_log_file,
                ("Method call", "Exception raised", "Reason for error"),
            )
            error_log_writer.writeheader()

            for row in error_log_data:
                error_log_writer.writerow(row)

    def test_method_decoration(self):
        """Test {self.callable_name} decoration."""
        student_class = getattr(self.module, self.class_name)
        # __dict__ stores method decorations
        student_method = student_class.__dict__[self.method_name]

        if self.expected_decoration is None and not isinstance(
            student_method, FunctionType
        ):
            self.fail(
                (
                    f"{self.callable_name} has been decorated with "
                    f"{type(student_method)} unexpectedly."
                ),
                {0},
            )
        if self.expected_decoration is classmethod and not isinstance(
            student_method, classmethod
        ):
            self.fail((f"{self.callable_name} is not a class method."), {0})
        if self.expected_decoration is staticmethod and not isinstance(
            student_method, staticmethod
        ):
            self.fail((f"{self.callable_name} is not a static method."), {0})


# marker.test.case.class_.py
class MarkerClassTestCase(MarkerCallableTestCase):
    """Abstract test case for inheritance, instantiation, and attributes.

    Class attributes
    ----------------
    error_message_log : str
        Filepath for the error message log (CSV file).
    indent : str
        Used for indentation of error message reporting.
    numpydoc_errors_to_ignore : str
        Contins the numpydoc error codes to ignore. Used in
        test_numpydoc.

    Abstract class attributes
    -------------------------
    callable_name : str
        The name of the class being tested in the student's file.
    expected_bases : Sequence of types
        Expected order of inherited classes. Used in test_inheritance.
    expected_properties : Container
        Expected properties in this class. Used in test_attributes_properties.
    expected_signature : dict
        This is an abstract attribute/property which specifies the expected
        signatures for this class' methods (including __init__). The keys are
        method names (str) and valueus are dictionary whose keys are the
        parameters (str) for this method (excluding self) and the values are
        dictionaries, which must contain a "keyword-only":bool item (specifying
        whether this parameter should be keyword-only), and an optional
        "default value" key whose value is the expected default item. This
        attribute is checked in test_function_signature. The insertion order
        for the non-keyword-only parameters also specifies the expected order
        of these parameters.
    inputs_attributes_properties : Collection
        Should consist of triples (p_args, k_args, attribute_data, properties),
        where p_args and k_args are the positional and keyword arguments for
        the class' __init__ method, attribute_data is a dictionary with
        attribute names (str) as keys and corresponding values for this
        instance created from the provided arguments, and properties is a
        Container of attribute names which should be properties. The values can
        be Templates, which will be realised before comparison with student's
        solution.
    invalid_inputs : dict
        The keys are method names (str) and valuese are the inputs for testing
        the method which should raise exceptions, which should consist of
        (p_args, k_args) pairs, where p_args is a Sequence of positional
        arguments, and k_args is a dictionary of keyword-argument:value pairs.
        Used by test_method_errors.
    submission_file_name : str
        The filename for the student's submission. Should be in the same directory
        as the test file.

    Properties
    ----------
    submission_module_name : str
        Name of the imported student module (submission_file_name with ".py" suffix
        removed).

    Examples
    --------
    To test the signature of
        class C:
            def __init__(self, a, b=2, *, c, d="foo"):
                ...
    use:
        expected_signature = {
            "self": {"keyword-only": False},
            "a": {"keyword-only": False},
            "b": {"keyword-only": False, "default value": 2},
            "c": {"keyword-only": True},
            "d": {"keyword-only": True, "default value": "foo"}
        }
    """

    # Properties
    # region
    @property
    @abstractmethod
    def expected_bases(self):
        """Order of expected inheritance in submission.

        Returns
        -------
        Sequence of types
        """

    @property
    @abstractmethod
    def expected_properties(self):
        """Expected properties in submission.

        Returns
        -------
        Container
        """

    @property
    @abstractmethod
    def inputs_attributes_properties(self):
        """Inputs and expected attributes and properties in submission.

        Returns
        -------
        Collection
        """

    # endregion

    def compare_attributes(self, name, submission_attr, expected_attr):
        """Compare attributes from submission and expected values.

        Parameters
        ----------
        name : str
            Name of the attribute.
        submission_attr
            Attribute from submission.
        expected_attr
            Expected attribute.

        Returns
        -------
        bool
        """
        return submission_attr == expected_attr

    # Test methods
    # region
    def test_attributes_properties(self):
        """Test {self.callable_name} attributes and properties."""
        student_class = getattr(self.module_template, self.callable_name).realised
        call_failed = False

        # Test attribute/property values
        for p_args, k_args, attribute_data in self.inputs_attributes_properties:
            p_args = tuple(
                p_arg.realised if isinstance(p_arg, Template) else p_arg
                for p_arg in p_args
            )
            k_args = {
                (k_arg.realised if isinstance(k_arg, Template) else k_arg): (
                    value.realised if isinstance(value, Template) else value
                )
                for k_arg, value in k_args.items()
            }
            attribute_data = {
                (
                    attribute_name.realised
                    if isinstance(attribute_name, Template)
                    else attribute_name
                ): (
                    attribute_value.realised
                    if isinstance(attribute_value, Template)
                    else attribute_value
                )
                for attribute_name, attribute_value in attribute_data.items()
            }
            argument_list = tuple(map(repr, p_args)) + tuple(
                f"{k_arg}={value}" for k_arg, value in k_args.items()
            )
            call_string = f"{self.callable_name}(" + ", ".join(argument_list) + ")"

            try:
                student_original_output = student_class(*p_args, **k_args)
                student_output = student_original_output
            # pylint: disable=broad-exception-caught
            except Exception as exception:
                call_failed = True
                lines = format_exception(exception, exception, exception.__traceback__)
                n_lines = len(lines)
                i = 0
                search_string = abspath(self.submission_file_name).casefold()

                while i < n_lines:
                    if search_string in lines[i].casefold():
                        break

                    i += 1

            if call_failed:
                self.fail(
                    (
                        f"{self.callable_name} failed for the following call:",
                        call_string,
                        "\nSee the error message below for more information:",
                        "".join(lines[i:]),
                    ),
                    {0, 2},
                )

            for attribute_name, expected_value in attribute_data.items():
                if isinstance(attribute_name, Template):
                    attribute_name = attribute_name.realised

                if isinstance(expected_value, Template):
                    expected_value = expected_value.realised

                if hasattr(student_output, attribute_name):
                    attribute = getattr(student_output, attribute_name)

                    if not self.compare_attributes(
                        attribute_name, attribute, expected_value
                    ):
                        self.fail(
                            (
                                f"The following instance has an incorrect value for the {attribute_name} attribute"
                                f"{self.indent}{call_string}.{attribute_name}"
                                f"== {attribute}.",
                                "Correct attribute value should be "
                                f"{expected_value}.",
                            ),
                            {0, 2},
                        )
                else:
                    self.fail(
                        (
                            f"The following instance has no {attribute_name} attribute:",
                            f"{self.indent}{call_string}",
                        ),
                        {0},
                    )

        # Check property decoration
        missing_properties = []

        for property_name in self.expected_properties:
            if not isinstance(getattr(student_class, property_name), property):
                missing_properties.append(property_name)

        if missing_properties:
            self.fail(
                (
                    f"{self.callable_name} has the following missing properties:",
                    self.indent + ", ".join(missing_properties) + ".",
                ),
                {0, 1},
            )

    def test_bases(self):
        """Test {self.callable_name} parent classes."""
        expected_bases = tuple(
            base.realised if isinstance(base, Template) else base
            for base in self.expected_bases
        )

        if not expected_bases:
            expected_bases = (object,)

        student_class = getattr(self.module, self.callable_name)

        if student_class.__bases__ != expected_bases:
            self.fail(
                (
                    f"{self.callable_name} does not have the correct parents. "
                    "Check the assignment instructions.",
                ),
                {0},
            )

    def test_class_errors(self):
        """Test {self.callable_name} raises errors for invalid inputs."""
        student_solution = getattr(self.module, self.callable_name)
        error_log_data = []

        for p_args, k_args, reason in self.invalid_inputs:
            p_args = tuple(
                p_arg.realised if isinstance(p_arg, Template) else p_arg
                for p_arg in p_args
            )
            k_args = {
                (k_arg.realised if isinstance(k_arg, Template) else k_arg): (
                    value.realised if isinstance(value, Template) else value
                )
                for k_arg, value in k_args.items()
            }
            arguments = list(map(repr, p_args)) + [
                f"{arg}={repr(value)}" for arg, value in k_args.items()
            ]
            call_string = f"{self.callable_name}(" + ", ".join(arguments) + ")"

            try:
                student_solution(*p_args, **k_args)
            # pylint: disable=broad-exception-caught
            except Exception as exception:
                error_log_data.append(
                    {
                        "Class call": call_string,
                        "Exception raised": exception,
                        "Reason for error": reason,
                    }
                )
            else:
                self.fail(
                    (
                        "No error was raised for the following class call:",
                        f"{self.indent}{call_string}",
                        f"An error should have been raised when {reason}.",
                    ),
                    {0, 2},
                )

        with open(
            self.error_log_filepath, "w", encoding="utf-8", newline=""
        ) as error_log_file:
            error_log_writer = DictWriter(
                error_log_file,
                ("Class call", "Exception raised", "Reason for error"),
            )
            error_log_writer.writeheader()

            for row in error_log_data:
                error_log_writer.writerow(row)

    def test_class_exists(self):
        """Test {self.callable_name} belongs to {self.submission_file_name}."""
        if not hasattr(self.module, self.callable_name):
            self.fail(
                (
                    f"Cannot find {self.callable_name} class in "
                    f"{self.submission_file_name}. Check the spelling of your "
                    "function, including capitalisation.",
                ),
                {0},
            )

        student_class = getattr(self.module, self.callable_name)

        if not isclass(student_class):
            self.fail(
                (
                    f"{self.callable_name} is not a class in "
                    f"{self.submission_file_name}:",
                    f"{self.indent}{self.callable_name}={student_class}.",
                ),
                {0, 1},
            )

    def test_class_signature(self):
        """Test {self.callable_name} signature."""
        student_signature = signature(getattr(self.module, self.callable_name))

        student_parameters = set(student_signature.parameters)
        expected_parameters = set(self.expected_signature)
        expected_keyword_only_parameters = set()
        expected_non_keyword_only_parameters = []

        for arg, data in self.expected_signature.items():
            if data["keyword-only"]:
                expected_keyword_only_parameters.add(arg)
            else:
                expected_non_keyword_only_parameters.append(arg)

        lines = []

        if missing_parameters := expected_parameters - student_parameters:
            lines.append(
                "The following parameters are not found in "
                f"{self.callable_name}. Check the spelling of these "
                "parameters:"
            )
            n_missing_parameters = len(missing_parameters)

            for i, missing_parameter in enumerate(missing_parameters):
                suffix = "." if i == n_missing_parameters - 1 else ","
                lines.append(self.indent + missing_parameter + suffix)

        if extra_parameters := student_parameters - expected_parameters:
            lines.append(
                "The following parameters are not expected to be defined in "
                f"{self.callable_name}.__init__. Check the spelling of these "
                "parameters and remove them if they are not specified in the "
                "assessment instructions:"
            )
            n_extra_parameters = len(extra_parameters)

            for i, extra_parameter in enumerate(extra_parameters):
                suffix = "." if i == n_extra_parameters - 1 else ","
                lines.append(self.indent + extra_parameter + suffix)

        if lines:
            self.fail(lines, set(range(len(lines))))

        student_keyword_only_parameters = set()
        student_non_keyword_only_parameters = []

        for arg, data in student_signature.parameters.items():
            if data.kind == Parameter.KEYWORD_ONLY:
                student_keyword_only_parameters.add(arg)
            else:
                student_non_keyword_only_parameters.append(arg)

        lines = []

        # Check keyword-only/non-keyword-only parameters
        if set(student_keyword_only_parameters) != expected_keyword_only_parameters:
            if (
                extra_keyword_only_parameters := student_keyword_only_parameters
                - expected_keyword_only_parameters
            ):
                lines.append("The following parameters should not be keyword-only:")
                n_extra_keyword_only_parameters = len(extra_keyword_only_parameters)

                for i, extra_keyword_only_parameter in enumerate(
                    extra_keyword_only_parameters
                ):
                    suffix = "." if i == n_extra_keyword_only_parameters - 1 else ","
                    lines.append(self.indent + extra_keyword_only_parameter + suffix)

                lines.append("\n")

            if (
                extra_non_keyword_only_parameters := expected_keyword_only_parameters
                - student_keyword_only_parameters
            ):
                lines.append("The following parameters should be keyword-only:")
                n_extra_non_keyword_only_parameters = len(
                    extra_non_keyword_only_parameters
                )

                for i, extra_non_keyword_only_parameter in enumerate(
                    extra_non_keyword_only_parameters
                ):
                    suffix = (
                        "." if i == n_extra_non_keyword_only_parameters - 1 else ","
                    )
                    lines.append(
                        self.indent + extra_non_keyword_only_parameter + suffix
                    )

                lines.append("\n")
        elif (
            student_non_keyword_only_parameters != expected_non_keyword_only_parameters
        ):
            lines.append(
                "The non-keyword-only parameters are in the incorrect order. "
                "Check the assignment instructions."
            )

        if lines:
            self.fail(lines, set(range(len(lines))))

        # Check default values
        parameter_default_errors = {"missing": [], "unexpected": [], "incorrect": []}

        for arg, data in self.expected_signature.items():
            if "default value" in data:
                if student_signature.parameters[arg].default == Parameter.empty:
                    parameter_default_errors["missing"].append(arg)
                else:
                    expected_default_value = data["default value"]

                    if isinstance(expected_default_value, Template):
                        expected_default_value = expected_default_value.realise

                    if (
                        student_signature.parameters[arg].default
                        != expected_default_value
                    ):
                        parameter_default_errors["incorrect"].append(
                            (arg, student_signature.parameters[arg].default)
                        )
            elif student_signature.parameters[arg].default != Parameter.empty:
                parameter_default_errors["unexpected"].append(arg)

        lines = []

        for error_type, args_data in parameter_default_errors.items():
            if args_data:
                if error_type == "incorrect":
                    lines.append(
                        "The following parameters have incorrect default values in"
                        f" {self.callable_name}:"
                    )
                    n_args = len(args_data)

                    for i, (arg, student_default) in enumerate(args_data):
                        suffix = "." if i == n_args - 1 else ","
                        lines.append(
                            self.indent + arg + f" (default={student_default})" + suffix
                        )

                    lines.append("\n")
                else:
                    lines.append(
                        f"The following parameters have {error_type} default "
                        f"values in {self.callable_name}:"
                    )
                    n_args = len(args_data)

                    for i, arg in enumerate(args_data):
                        suffix = "." if i == n_args - 1 else ","
                        lines.append(self.indent + arg + suffix)

                    lines.append("\n")

        if lines:
            self.fail(lines[:-1], set(range(len(lines) - 1)))


# Add tests here
class TestAMF3PrepModule(MarkerModuleTestCase):
    allowed_imports = frozenset()
    submission_file_name = "AMF3_prep.py"


class TestAMF3PrepAsset(TestAMF3PrepModule, MarkerClassTestCase):
    callable_name = "Asset"
    expected_bases = ()
    expected_signature = {
        "name": {"keyword-only": False},
        "current_price": {"keyword-only": False},
        "dividend_yield": {"default value": 0.0, "keyword-only": False},
    }
    expected_properties = ()
    inputs_attributes_properties = (
        (
            ["LLOY"],
            {"current_price": 70.61, "dividend_yield": 0.03},
            {"name": "LLOY", "current_price": 70.61, "dividend_yield": 0.03},
        ),
        (
            ["HLN", 392.7],
            {"dividend_yield": 0.0},
            {"name": "HLN", "current_price": 392.7, "dividend_yield": 0.0},
        ),
        (
            ["NWG", 466.2, 0.01],
            {},
            {"name": "NWG", "current_price": 466.2, "dividend_yield": 0.01},
        ),
        (
            ["VOD", 74.87, 0.0],
            {},
            {"name": "VOD", "current_price": 74.87, "dividend_yield": 0.0},
        ),
        (
            ["IAG", 293.35],
            {},
            {"name": "IAG", "current_price": 293.35, "dividend_yield": 0.0},
        ),
        (
            ["BARC", 303.6],
            {},
            {"name": "BARC", "current_price": 303.6, "dividend_yield": 0.0},
        ),
        (
            [],
            {"name": "MNG", "current_price": 227.5, "dividend_yield": 0.0},
            {"name": "MNG", "current_price": 227.5, "dividend_yield": 0.0},
        ),
        (
            [],
            {"name": "BP.", "current_price": 440.15},
            {"name": "BP.", "current_price": 440.15, "dividend_yield": 0.0},
        ),
        (
            ["GLEN"],
            {"current_price": 314.98, "dividend_yield": 0.02},
            {"name": "GLEN", "current_price": 314.98, "dividend_yield": 0.02},
        ),
    )
    invalid_inputs = (
        (["HLN", -392.7], {"dividend_yield": 0.0}, "current_price is negative"),
        (["VOD", -74.87, 0.0], {}, "current_price is negative"),
        (["IAG", -293.35], {}, "current_price is negative"),
        (["BARC", 0.0], {}, "current_price is zero"),
        (
            [],
            {"name": "MNG", "current_price": 0.0, "dividend_yield": 0.0},
            "current_price is zero",
        ),
        ([], {"name": "BP.", "current_price": 0.0}, "current_price is zero"),
        (
            ["LLOY"],
            {"current_price": 70.61, "dividend_yield": -0.03},
            "dividend_yield is negative",
        ),
        (["NWG", 466.2, -0.01], {}, "dividend_yield is negative"),
        (
            ["GLEN"],
            {"current_price": 314.98, "dividend_yield": -0.02},
            "dividend_yield is negative",
        ),
    )


test_data = (
    (TestAMF3PrepModule("test_file_exists"), ()),
    (TestAMF3PrepModule("test_execution"), ("test_file_exists",)),
    (TestAMF3PrepModule("test_imports"), ("test_execution",)),
    (TestAMF3PrepAsset("test_class_exists", "test_Asset_exists"), ("test_execution",)),
    (
        TestAMF3PrepAsset("test_class_signature", "test_Asset_signature"),
        ("test_Asset_exists",),
    ),
    (
        TestAMF3PrepAsset("test_attributes_properties", "test_Asset_attributes"),
        ("test_Asset_signature",),
    ),
    (
        TestAMF3PrepAsset("test_class_errors", "test_Asset_errors"),
        ("test_Asset_signature",),
    ),
)
test_suite = MarkerTestSuite(test_data)


if __name__ == "__main__":
    MarkerTestRunner("Test log.txt").run(test_suite)
