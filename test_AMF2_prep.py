"""Compiled test script for Marker package.

Compiled at 2025-02-26 14:33:58.244546.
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
from collections.abc import Collection, Sequence
from contextlib import redirect_stdout
from csv import DictWriter
from datetime import datetime
from importlib import import_module
from importlib.util import module_from_spec, spec_from_file_location
from inspect import isfunction, Parameter, signature, isclass
from io import StringIO
from logging import (
    INFO as LOG_INFO_LEVEL,
    FileHandler,
    basicConfig as logBasicConfig,
    info as logInfo,
    StreamHandler,
)
from math import isclose
from numpy import ndarray
from os import fspath, PathLike
from os.path import abspath, isfile
from pathlib import Path
from string import printable
import sys
from tempfile import TemporaryFile
from textwrap import fill, wrap, indent
from traceback import TracebackException, format_exception
from types import FunctionType
from unittest import TestSuite, skip, TextTestRunner, TextTestResult, TestCase
from unittest.util import strclass
from numpydoc.validate import validate as numpydoc_validate
from pycodestyle import StyleGuide


# marker.test.result.py
class MarkerTestResult(TextTestResult):
    """Abstract subclass with suppression of tracebacks."""

    suppress_traceback: bool

    def _exc_info_to_string(self, err, test):
        exctype, value, tb = err
        tb = self._clean_tracebacks(exctype, value, tb, test)
        te = TracebackException(
            exctype, value, tb, capture_locals=self.tb_locals, compact=True
        )
        # Remove traceback
        # pylint: disable=invalid-name, consider-using-f-string
        msgLines = list(te.format())[3:]

        if self.buffer:
            output = sys.stdout.getvalue()
            error = sys.stderr.getvalue()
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
def import_from_path(module_name, file_path):
    """Import module from path.

    Parameters
    ----------
    module_name : str
        Name of the imported module.
    file_path : PathLike
        Path to file to import as module.

    Raises
    ------
    FileNotFoundError
        If file_path does not exist.
    ImportError
        If file_path could not be imported.
    TypeError
        If module_name is not a str.
        If file_path is not a PathLike.

    Returns
    -------
    module

    Notes
    -----
    Adapted from https://docs.python.org/3/library/importlib.html#importing-a-source-file-directly
    """
    if not isinstance(module_name, str):
        raise TypeError(f"{module_name=} should be a str.")
    if not isinstance(file_path, PathLike):
        raise TypeError(f"{file_path=} should be PathLike.")

    if not Path(file_path).exists():
        raise FileNotFoundError(f"{file_path=} does not exist.")

    spec = spec_from_file_location(module_name, str(file_path))

    if spec is None:
        raise ImportError(f"{file_path=} cannot be imported.")

    module = module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)

    return module


def validate_path(path, exists=None):
    """Check path is valid and convert to Path.

    Parameters
    ----------
    path : str | PathLike
    exists : bool or {None}, default=None
        If provided, indicates whether the file should exist or not.

    Raises
    ------
    TypeError
        If path is not a str nor PathLike.
        If exists is not a bool nor None.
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

    if isinstance(path, str):
        path_str = path
        stripped_path_str = path_str.strip()

        if not (stripped_path_str.isprintable() and stripped_path_str):
            raise ValueError(
                f"{path=} should be printable and contain a non-whitespace character."
            )

        path = Path(stripped_path_str)
    elif isinstance(path, PathLike):
        path_str = fspath(path)

        if not path_str.isprintable():
            raise ValueError(f"{path=} should be printable.")

        path = Path(path)
    else:
        raise TypeError(f"{path=} should be a str or PathLike.")

    if exists is not None and path.exists() != exists:
        not_str = "" if exists else "not "
        raise ValueError(f"{path=} does {not_str}exist.")

    return path


def verify_strip(string):
    """Check printable, and return stripped version.

    Parameters
    ----------
    string : str
        Should be printable and contain a non-whitespace character.

    Raises
    ------
    TypeError
        If string is not a str.
    ValueError
        If string is not printable.
        If string contains only whitespace characters.

    Returns
    -------
    str
        Stripped version of string.
    """
    if not isinstance(string, str):
        raise TypeError(f"{string=} should be a str.")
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


# marker.test.case.base.py
class MarkerBaseTestCase(ABC, TestCase):
    """Abstract base class for testing a Submission.

    Parameters
    ----------
    methodName : str
        Name of method to test.
    methodId : str or {None}, default=None
        Identifiable name for this instance. If not provided, methodName will
        be used instead.

    Class attributes
    ----------------
    error_message_log : str
        Filepath for the error message log (CSV file).
    indent : str
        Used for indentation of error message reporting.

    Abstract class attributes
    -------------------------
    submission_file_name : str
        The filename for the student's submission. Should be in the same directory
        as the test file.

    Instance attributes
    -------------------
    id_ : str

    Properties
    ----------
    submission_module_name : str
        Name of the imported student module (submission_file_name with ".py" suffix
        removed).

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

    def __init__(self, methodName="runTest", methodId=None):
        super().__init__(methodName)

        if methodId is None:
            methodId = methodName

        # pylint: disable=invalid-name
        self.methodId = verify_strip(methodId)

    # Class attributes
    # region
    error_log_filename = "Error log.csv"
    indent = "  "
    longMessage = False
    test_log_filename = "Test results.log"
    # endregion

    # Properties
    # region
    @property
    @abstractmethod
    def submission_file_name(self):
        """Filename of student's submission."""

    @property
    def submission_module_name(self):
        """Module name corresponding to student's submission."""
        return self.submission_file_name.removesuffix(".py")

    # endregion

    # Testing methods
    # region
    def fail(self, msg, lines_to_wrap=frozenset(), *, width=70):
        """Pretty print message within width limit.

        Parameters
        ----------
        msg : Sequence of strs
            Text to be printed. Separate lines will be interpreted as a
            newline.
        lines_to_wrap : Container of ints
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

        raise self.failureException("\n".join(msg)[len(prefix) :])

    def shortDescription(self):
        """Return evaluated docstring.

        Returns
        -------
        str
        """
        return getattr(self, self._testMethodName).__doc__.format(self=self)

    def __str__(self):
        return f"{self.methodId} ({strclass(self.__class__)}.{self._testMethodName})"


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

    @property
    def test_ids(self):
        for test_case in self.test_cases:
            yield test_case.methodId

    def update_submission_file_name(self, submission_file_name):
        """Update submission_file_name in test_cases.

        Parameters
        ----------
        submission_file_name : str

        Raises
        ------
        TypeError
            If submission_file_name is not a str.
        """
        if not isinstance(submission_file_name, str):
            raise TypeError(f"{submission_file_name=} is not a str.")

        for test_case in self.test_cases:
            test_case.submission_file_name = submission_file_name


# marker.test.case.module.py
class MarkerModuleTestCase(MarkerBaseTestCase):
    """Abstract class for testing a student's file.

    Class attributes
    ----------------
    error_message_log : str
        Filepath for the error message log (CSV file).
    indent : str
        Used for indentation of error message reporting.
    pycodestyle_issues_to_ignore : Container
        Contains the pycodestyle error and warning codes to ignore. Used in
        test_pycodestyle.

    Abstract class attributes
    -------------------------
    allowed_imports : Collection of str
        Lists the names (str) of allowed modules imports in the student's
        submission. Allowing a module/package will allow all submodules to be
        imported too.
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

    # Class attributes
    # region
    pycodestyle_issues_to_ignore = frozenset(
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
    # endregion

    # Properties
    # region
    @property
    @abstractmethod
    def allowed_imports(self):
        """Names of imports allowed in submissions.

        Returns
        -------
        Container of str
        """

    # endregion

    # Class methods
    # region
    @classmethod
    def pycodestyle_report(cls, issues, *, ignore=frozenset()):
        """Creates custom pycodestyle report.

        Parameters
        ----------
        issues : dict
            Keys are pycodestyle error codes and values are dictionaries
            mapping line numbers to characters on those lines where the errors
            occur.
        ignore : frozenset, default=frozenset()
            Error codes to ignore.

        Returns
        -------
        str
            Pycodestyle report.
        """
        message = []

        for issue in issues:
            if issue.split(" ", 1)[0] not in ignore:
                message.append(f"{cls.indent}{issue}:")
                for line_number, char_numbers in issues[issue].items():
                    plural = "s" if len(char_numbers) > 1 else ""
                    message.append(
                        2 * cls.indent
                        + f"Line {line_number}; Character{plural} "
                        + ", ".join(char_numbers)
                    )

        return "\n".join(message)

    # endregion

    # Test methods
    # region
    def test_file_exists(self):
        """Test {self.submission_file_name} belongs to the same directory."""
        if not isfile(self.submission_file_name):
            self.fail(
                (
                    f"Cannot find {self.submission_file_name} in this directory. "
                    "Please ensure your solution is placed within the same "
                    f"directory as {Path(__file__).name} and/or rename your "
                    f"solution file to {self.submission_file_name}.",
                ),
                {0},
            )

    def test_execution(self):
        """Test {self.submission_file_name} is executable."""
        execution_failed = False

        try:
            import_module(self.submission_module_name)
        # pylint: disable=broad-exception-caught
        except Exception as exception:
            execution_failed = True
            lines = format_exception(exception)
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
                    "".join(lines[i:]),
                ),
                {0},
            )

    def test_imports(self):
        """Test imports in {self.submission_file_name}."""
        with open(self.submission_file_name, encoding="utf-8") as student_file:
            student_ast = ast_parse(student_file.read(), self.submission_file_name)

        student_imported_modules = set()

        for node in ast_iter_child_nodes(student_ast):
            if isinstance(node, Import):
                student_imported_modules.update(
                    child_node.name.split(".", 1)[0] for child_node in node.names
                )
            elif isinstance(node, ImportFrom):
                student_imported_modules.add(node.module.split(".")[0])

        if not student_imported_modules <= self.allowed_imports:
            self.fail(
                (
                    "Your file imported the following disallowed modules:",
                    self.indent
                    + ", ".join(sorted(student_imported_modules - self.allowed_imports))
                    + ".\n",
                    "Only the following modules can be imported:",
                    self.indent + ", ".join(sorted(self.allowed_imports)) + ".",
                ),
                {0, 2},
            )

    def test_pycodestyle(self):
        """Test {self.submission_file_name} for PEP 8 issues."""
        with TemporaryFile("w+") as temp_file:
            sys.stdout = temp_file
            style = StyleGuide()
            style_check_result = style.check_files((self.submission_file_name,))
            sys.stdout = sys.__stdout__
            temp_file.seek(0)
            style_check_message = temp_file.read()

        lines = style_check_message.strip().split("\n")

        pep8_issues = {}

        if style_check_message:
            for line in lines:
                _, issue_line_number, issue_char_number, issue = line.split(":", 3)
                issue = issue[1:]

                if issue[:4] in ("E303", "E501"):
                    self.assertTrue(" (" in issue)
                    i = issue.index(" (")
                    self.assertTrue(issue[i:].count(")"), 1)
                    issue = issue[:i]

                pep8_issues.setdefault(issue, {})
                pep8_issues[issue].setdefault(issue_line_number, [])
                pep8_issues[issue][issue_line_number].append(issue_char_number)

        if not style_check_result.messages.keys() <= self.pycodestyle_issues_to_ignore:
            pycodestyle_report = self.pycodestyle_report(
                pep8_issues, ignore=self.pycodestyle_issues_to_ignore
            )
            self.fail(
                (
                    "Solution has the following PEP8 issues:",
                    *pycodestyle_report.split("\n"),
                ),
                {0},
            )


# marker.test.case.callable.py
class MarkerCallableTestCase(MarkerBaseTestCase):
    """Abstract class for testing a callable in a student's file.

    Class attributes
    ----------------
    error_message_log : str
        Filepath for the error message log (CSV file)
    expected_output_type : type or Template or {None}, default=None
        Type of the expected output. Used in test_function_output. If None,
        type will not be tested.
    indent : str
        Used for indentation of error message reporting.
    numpydoc_errors_to_ignore : str
        Contins the numpydoc error codes to ignore. Used in
        test_numpydoc.

    Abstract class attributes
    -------------------------
    callable_name : str
        Name of the callable to be tested in the student's file.
    expected_signature : dict
        This is an abstract attribute/property which specifies the expected
        function/class signature. The keys are parameters (str) and the values
        are dictionaries, which must contain a "keyword-only":bool item
        (specifying whether this parameter should be keyword-only), and an
        optional "default value" key whose value is the expected default item.
        This attribute is checked in test_function_signature. The insertion
        order for the non-keyword-only parameters also specifies the expected
        order of these parameters.
    invalid_inputs : Collection
        The inputs for testing the callable which should raise exceptions.
        Should consist of (p_args, k_args) pairs, where p_args is a Sequence of
        positional arguments, and k_args is a dictionary of
        keyword-argument:value pairs. Used by test_function_errors.
    submission_file_name : str
        The filename for the student's submission. Should be in the same directory
        as the test file.

    Properties
    ----------
    check_output_type : bool
        Equal to expected_output_type is not None.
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

    # Class attributes
    # region
    expected_output_type = None
    numpydoc_errors_to_ignore = frozenset(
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
    # endregion

    # Properties
    # region
    @property
    @abstractmethod
    def callable_name(self):
        """Name of callable in submission.

        Returns
        -------
        str
        """

    @property
    def check_output_type(self):
        """Check whether output types will be checked.

        Returns
        -------
        bool
        """
        return hasattr(self, "output_checker") or self.expected_output_type is not None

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
            elif numpydoc_errors:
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

                    for i, line in enumerate(": ".join(*error).splitlines()):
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

    Attributes
    ----------
    log_path : str
        Stripped version of parameter.
    """

    def __init__(self, log_path):
        if not isinstance(log_path, str):
            raise TypeError(f"{log_path=} should be a str.")

        self.log_path = log_path.strip()

        if not (self.log_path.isprintable() and self.log_path):
            raise ValueError(
                f"{log_path=} is not printable or contains only whitespace"
                " characters."
            )

    def run(self, test_suite):
        """Run tests in order, skipping tests with failed dependencies.

        Parameters
        ----------
        test_suite : MarkerTestSuite
            Test suite to run. If an MarkerTestSuite, tests will be run in
            order (based on test_cases attribute), skipping over tests with
            failed dependencies.

        Raises
        ------
        TypeError
            If test_suite is not an MarkerTestSuite.
        """
        if not isinstance(test_suite, MarkerTestSuite):
            raise TypeError(f"{test_suite=} should be an MarkerTestSuite.")

        n_tests = len(test_suite)
        test_results = {}
        stream = StringIO()
        text_test_runner = TextTestRunner(
            stream, resultclass=MarkerTestResult, verbosity=2
        )
        test_seperator = "." * 70
        summary_seperator = "~" * 70
        # pylint: disable=consider-using-f-string
        summary_header = "\n".join(
            (summary_seperator, "{:^70}".format("SUMMARY"), summary_seperator, "")
        )

        # Setup log
        with open(self.log_path, "w", encoding="utf-8") as log_file:
            log_file.write(f"Tests ran at {datetime.now()}\n\n")

        handlers = [FileHandler(self.log_path), StreamHandler()]
        logBasicConfig(level=LOG_INFO_LEVEL, format="%(message)s", handlers=handlers)

        for i, test_case in enumerate(test_suite.test_cases):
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

            test_result = text_test_runner.run(test_case)
            logInfo(stream.getvalue())
            stream.truncate(0)
            stream.seek(0)

            if i != n_tests - 1:
                logInfo(f"\n{test_seperator}\n")

            if failed_dependencies:
                test_results[test_id] = "skipped"
            else:
                test_results[test_id] = (
                    "successful" if test_result.wasSuccessful() else "unsuccessful"
                )

        logInfo(summary_header)

        if all(status == "successful" for status in test_results.values()):
            message = "All tests passed successfully!"
            logInfo(message)
        else:
            test_results_by_status = {}

            for test_id, test_result in test_results.items():
                test_results_by_status.setdefault(test_result, []).append(test_id)

            messages = []

            for status in ("successful", "unsuccessful", "skipped"):
                if status in test_results_by_status:
                    message = "\n".join(
                        (f"The following tests were {status}:",)
                        + tuple(
                            f"  {test_id},"
                            for test_id in test_results_by_status[status]
                        )
                    )
                    message = message[:-1] + "."
                    messages.append(message)

            message = "\n\n".join(messages)
            logInfo(message)

        return test_results


# marker.test.case.function.py
class MarkerFunctionTestCase(MarkerCallableTestCase):
    """Abstract class for testing a function in a student's file.

    Class attributes
    ----------------
    check_output_isclose : bool
        Indicates whether numerical output types should be compared with
        expected output with a tolerance, using math.isclose. Setting to False
        enforces exact checks.x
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

    # Class attributes
    # region
    check_output_isclose = True
    # endregion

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
        student_solution = import_module(self.submission_module_name)

        if not hasattr(student_solution, self.callable_name):
            self.fail(
                (
                    f"Cannot find {self.callable_name} function in "
                    f"{self.submission_file_name}. Check the spelling of your "
                    "function, including capitalisation.",
                ),
                {0},
            )

        student_function = getattr(student_solution, self.callable_name)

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
        student_solution = import_module(self.submission_module_name)
        student_signature = signature(getattr(student_solution, self.callable_name))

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
        student_solution = getattr(
            import_module(self.submission_module_name), self.callable_name
        )
        call_failed = False

        for p_args, k_args, expected_outputs in self.inputs_and_outputs:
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

            arguments = list(map(str, p_args)) + [
                f"{arg}={repr(value)}" for arg, value in k_args.items()
            ]
            call_string = (
                f"{self.indent}{self.callable_name}(" + ", ".join(arguments) + ")"
            )

            try:
                with redirect_stdout(StringIO()) as student_print_output:
                    student_output = student_solution(*p_args, **k_args)
            # pylint: disable=broad-exception-caught
            except Exception as exception:
                call_failed = True
                lines = format_exception(exception)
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

                if student_print_output:
                    fail_messages.extend(
                        [
                            "\nThe following messages were printed by your code:",
                            indent(
                                student_print_output.getvalue().strip(), self.indent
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
                            f"{call_string} == {student_output}",
                        ),
                        {0},
                    )

            if self.check_output_isclose:
                if not any(
                    isclose(student_output, expected_output)
                    for expected_output in expected_outputs
                ):
                    self.fail(
                        (
                            f"{self.callable_name} output is not close to the "
                            "correct values for the following call:",
                            f"{call_string} == {student_output}\n",
                            "Expected outputs are "
                            + ", ".join(map(str(expected_outputs)))
                            + ".",
                        ),
                        {0},
                    )
            elif student_output not in expected_outputs:
                self.fail(
                    (
                        f"{self.callable_name} output is incorrect for the "
                        "following call:",
                        f"{call_string} == {student_output}\n",
                        "Expected outputs are "
                        + ", ".join(map(str(expected_outputs)))
                        + ".",
                    ),
                    {0},
                )

    def test_function_errors(self):
        """Test {self.callable_name} raises errors for invalid inputs."""
        student_solution = getattr(
            import_module(self.submission_module_name), self.callable_name
        )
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
            arguments = list(map(str, p_args)) + [
                f"{arg}={repr(value)}" for arg, value in k_args.items()
            ]
            call_string = (
                f"{self.indent}{self.callable_name}(" + ", ".join(arguments) + ")"
            )

            try:
                student_solution(*p_args, **k_args)
            # pylint: disable=broad-exception-caught
            except Exception as exception:
                error_log_data.append(
                    {
                        "Function call": call_string,
                        "Exception raised": exception,
                        "Reason for error": reason,
                    }
                )
            else:
                self.fail(
                    (
                        "No error was raised for the following function call:",
                        call_string,
                        f"An error should have been raised for {reason}.",
                    ),
                    {0, 2},
                )

        with open(
            self.error_log_filename, "w", encoding="utf-8", newline=""
        ) as error_log_file:
            error_log_writer = DictWriter(
                error_log_file,
                ("Function call", "Exception raised", "Reason for error"),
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
    check_output_isclose : bool
        Indicates whether numerical output types should be compared with
        expected output with a tolerance, using math.isclose. Setting to False
        enforces exact checks.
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
    check_output_isclose = True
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
        student_solution = import_module(self.submission_module_name)

        if hasattr(student_solution, self.class_name):
            student_class = getattr(student_solution, self.class_name)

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
        student_solution = import_module(self.submission_module_name)
        student_signature = signature(getattr(student_solution, self.callable_name))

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
        student_solution = getattr(
            import_module(self.submission_module_name), self.callable_name
        )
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

            init_arguments = list(map(str, init_p_args)) + [
                f"{init_k_arg}={repr(value)}"
                for init_k_arg, value in init_k_args.items()
            ]
            method_arguments = list(map(str, method_p_args)) + [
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
                student_class = getattr(student_solution, self.class_name)
                student_instance = student_class(*init_p_args, **init_k_args)
                student_method = getattr(student_instance, self.method_name)

                with redirect_stdout(StringIO()) as student_print_output:
                    student_output = student_method(*method_p_args, **method_k_args)
            # pylint: disable=broad-exception-caught
            except Exception as exception:
                call_failed = True
                lines = format_exception(exception)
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

                if student_print_output:
                    fail_messages.extend(
                        [
                            "\nThe following messages were printed by your code:",
                            indent(
                                student_print_output.getvalue().strip(), self.indent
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
                            f"{call_string} == {student_output}",
                        ),
                        {0},
                    )

            if self.check_output_isclose:
                if not any(
                    isclose(student_output, expected_output)
                    for expected_output in expected_outputs
                ):
                    self.fail(
                        (
                            f"{self.callable_name} output is not close to the "
                            "correct value for the following call:",
                            f"{call_string} == {student_output}\n",
                            "Expected output are "
                            + ", ".join(map(str(expected_outputs)))
                            + ".",
                        ),
                        {0},
                    )
            elif student_output not in expected_outputs:
                self.fail(
                    (
                        f"{self.callable_name} output is incorrect for the "
                        "following call:",
                        f"{call_string} == {student_output}\n",
                        "Expected outputs are "
                        + ", ".join(map(str(expected_outputs)))
                        + ".",
                    ),
                    {0},
                )

    def test_method_errors(self):
        """Test {self.callable_name} raises errors for invalid inputs."""
        student_solution = getattr(
            import_module(self.submission_module_name), self.callable_name
        )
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
            init_arguments = list(map(str, init_p_args)) + [
                f"{arg}={repr(value)}" for arg, value in init_k_args.items()
            ]
            method_arguments = list(map(str, method_p_args)) + [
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
                        f"An error should have been raised for {reason}.",
                    ),
                    {0, 2},
                )

        with open(
            self.error_log_filename, "w", encoding="utf-8", newline=""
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
        student_solution = import_module(self.submission_module_name)
        student_class = getattr(student_solution, self.class_name)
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

    # Test methods
    # region
    def test_attributes_properties(self):
        """Test {self.callable_name} attributes and properties."""
        student_class = getattr(
            import_module(self.submission_module_name), self.callable_name
        )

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
            argument_list = tuple(map(str, p_args)) + tuple(
                f"{k_arg}={value}" for k_arg, value in k_args.items()
            )
            call_string = f"{self.callable_name}(" + ", ".join(argument_list)
            student_instance = student_class(*p_args, **k_args)

            for attribute_name, expected_value in attribute_data.items():
                if isinstance(attribute_name, Template):
                    attribute_name = attribute_name.realised

                if isinstance(expected_value, Template):
                    expected_value = expected_value.realised

                if hasattr(student_instance, attribute_name):
                    attribute = getattr(student_instance, attribute_name)

                    if attribute != expected_value:
                        self.fail(
                            (
                                f"{call_string} has incorrect attribute " "value:",
                                f"{self.indent}{call_string}.{attribute_name} "
                                f"== {attribute}.",
                                "Correct attribute value should be "
                                f"{expected_value}.",
                            ),
                            {0, 2},
                        )
                else:
                    self.fail(
                        (f"{call_string} has no attribute {attribute_name}.",), {0}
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

        student_solution = import_module(self.submission_module_name)
        student_class = getattr(student_solution, self.callable_name)

        if student_class.__bases__ != expected_bases:
            self.fail(
                (
                    f"{self.callable_name} does not have the correct parents."
                    "Check the assignment instructions.",
                ),
                {0},
            )

    def test_class_errors(self):
        """Test {self.callable_name} raises errors for invalid inputs."""
        student_solution = getattr(
            import_module(self.submission_module_name), self.callable_name
        )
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
            arguments = list(map(str, p_args)) + [
                f"{arg}={repr(value)}" for arg, value in k_args.items()
            ]
            call_string = (
                f"{self.indent}{self.callable_name}(" + ", ".join(arguments) + ")"
            )

            try:
                student_solution(*p_args, **k_args)
            # pylint: disable=broad-exception-caught
            except Exception as exception:
                error_log_data.append(
                    {
                        "Call": call_string,
                        "Exception raised": exception,
                        "Reason for error": reason,
                    }
                )
            else:
                self.fail(
                    (
                        "No error was raised for the following class call:",
                        call_string,
                        f"An error should have been raised for {reason}.",
                    ),
                    {0, 2},
                )

        with open(
            self.error_log_filename, "w", encoding="utf-8", newline=""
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
        student_solution = import_module(self.submission_module_name)

        if not hasattr(student_solution, self.callable_name):
            self.fail(
                (
                    f"Cannot find {self.callable_name} class in "
                    f"{self.submission_file_name}. Check the spelling of your "
                    "function, including capitalisation.",
                ),
                {0},
            )

        student_class = getattr(student_solution, self.callable_name)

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
        student_solution = import_module(self.submission_module_name)
        student_signature = signature(getattr(student_solution, self.callable_name))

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


# Add tests here
from fractions import Fraction
from numbers import Real

from numpy import ndarray


class TestAMF2Prep(MarkerModuleTestCase, MarkerFunctionTestCase):
    """Tests for Problem Set 2 preparation task."""

    allowed_imports = frozenset({"csv", "fractions", "math", "numpy"})
    callable_name = "read_stock_prices"
    check_output_isclose = False
    check_output_type = True
    convert_output = tuple
    expected_signature = {
        "csv_filename": {"keyword-only": False},
        "stock": {"keyword-only": False},
        "stock_field": {"keyword-only": True},
        "price_field": {"keyword-only": True},
    }
    inputs_and_outputs = (
        (
            ("stock_data_prep_1.csv", "AAPL"),
            {"price_field": "High", "stock_field": "Symbol"},
            (
                (
                    Fraction(146627, 2000),
                    Fraction(14787, 200),
                    Fraction(737927, 10000),
                    Fraction(364273, 5000),
                    Fraction(707311, 10000),
                    Fraction(169089, 2500),
                ),
                (73.3135, 73.935, 73.7927, 72.8546, 70.7311, 67.6356),
            ),
        ),
        (
            ("stock_data_prep_2.csv",),
            {"price_field": "Low", "stock_field": "Stock", "stock": "ACME"},
            (
                (
                    Fraction(216619, 2000),
                    Fraction(270077, 2500),
                    Fraction(1080747, 10000),
                    Fraction(540781, 5000),
                    Fraction(43601, 400),
                    Fraction(1079389, 10000),
                ),
                (108.3095, 108.0308, 108.0747, 108.1562, 109.0025, 107.9389),
            ),
        ),
        (
            (),
            {
                "price_field": "Open",
                "stock_field": "Stock symbol",
                "stock": "MSFT",
                "csv_filename": "stock_data_prep_3.csv",
            },
            (
                (
                    Fraction(20142, 125),
                    Fraction(6777, 40),
                    Fraction(164253, 1000),
                    Fraction(8093, 50),
                    Fraction(6341, 40),
                    Fraction(147217, 1000),
                ),
                (161.136, 169.425, 164.253, 161.86, 158.525, 147.217),
            ),
        ),
    )
    invalid_inputs = ()
    output_converter = tuple
    submission_file_name = "AMF2_prep.py"

    @staticmethod
    def output_checker(output):
        return isinstance(output, (Sequence, ndarray)) and all(
            isinstance(item, Real) for item in output
        )


test_data = (
    (TestAMF2Prep("test_file_exists"), ()),
    (TestAMF2Prep("test_execution"), ("test_file_exists",)),
    (
        TestAMF2Prep("test_imports"),
        ("test_file_exists", "test_execution"),
    ),
    (
        TestAMF2Prep("test_function_exists"),
        ("test_file_exists", "test_execution"),
    ),
    (
        TestAMF2Prep("test_function_signature"),
        ("test_file_exists", "test_execution", "test_function_exists"),
    ),
    (
        TestAMF2Prep("test_function_output"),
        (
            "test_file_exists",
            "test_execution",
            "test_function_exists",
            "test_function_signature",
        ),
    ),
    (
        TestAMF2Prep("test_pycodestyle"),
        ("test_file_exists", "test_execution"),
    ),
    (
        TestAMF2Prep("test_numpydoc"),
        ("test_file_exists", "test_execution", "test_function_exists"),
    ),
)
test_suite = MarkerTestSuite(test_data)


if __name__ == "__main__":
    MarkerTestRunner("Test log.txt").run(test_suite)
