#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Feb 13 11:50:17 2025

@author: mariaoanacucu
"""

"""Unit tests for Problem Set 0 of Advanced Mathematical Finance (Part B).
Last updated 2025-02-06 13:59.
"""
from abc import ABC, abstractmethod
from ast import (
Import,
ImportFrom,
iter_child_nodes as ast_iter_child_nodes,
parse as ast_parse,
)
from contextlib import redirect_stdout
from csv import DictWriter
from datetime import datetime
from importlib import import_module
from inspect import isclass, isfunction, Parameter, signature
from io import StringIO
from math import isclose
from os.path import abspath, isfile
import sys
from tempfile import TemporaryFile
from textwrap import fill, indent, wrap
from traceback import format_exception, TracebackException
from types import FunctionType
from unittest import skip, TestCase, TextTestResult, TextTestRunner
from numpydoc.validate import validate
from pycodestyle import StyleGuide
# Text classes
# region
class AMF_TextTestResult(TextTestResult):
"""Abstract subclass for suppression of tracebacks."""
suppress_traceback: bool
def _exc_info_to_string(self, err, test):
exctype, value, tb = err
tb = self._clean_tracebacks(exctype, value, tb, test)
te = TracebackException(
exctype, value, tb, capture_locals=self.tb_locals, compact=True
)
# Remove traceback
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
class AMF_BaseTestCase(ABC, TestCase):
"""Abstract base class for testing a function or class in a student's file.
Class attributes
----------------
error_message_log : str
Filepath for the error message log (CSV file).
indent : str
Used for indentation of error message reporting.
input_module_name : str
Name of the imported student module (input_filename with ".py" suffix
removed).
Abstract class attributes
-------------------------
input_filename : str
The filename for the student's submission. Should be in the same folder
as the test file.
input_test_filename : str
The filename for the unit test file. Should be in the same folder as
the student's submission.
Examples
--------
To test the signature of
def f(a, b=2, *, c, d="foo"):
...
use:
expected_signature = {
"a": {"keyword-only": False},
"b": {"keyword-only": False, "default": 2},
"c": {"keyword-only": True},
"d": {"keyword-only": True, "default": "foo"}
}
"""
# Class attributes
# region
error_log_filename = "Error log.csv"
indent = " "
longMessage = False
test_log_filename = "Test results.log"
# endregion
# Properties
# region
@property
@abstractmethod
def input_filename(self):
pass
@property
def input_module_name(self):
return self.input_filename.removesuffix(".py")
@property
@abstractmethod
def input_test_filename(self):
pass
# endregion
# Testing methods
# region
def fail(self, lines, lines_to_wrap, *, width=70):
"""Pretty print message within width limit.
Parameters
----------
lines : Iterable of strs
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
lines = [prefix + lines[0]] + list(lines[1:])
for i, line in enumerate(lines):
if i in lines_to_wrap:
lines[i] = fill(line, width=width, replace_whitespace=False)
raise self.failureException("\n".join(lines)[len(prefix) :])
def shortDescription(self):
"""Return evaluated docstring.
Returns
-------
str
"""
return getattr(self, self._testMethodName).__doc__.format(self=self)
# endregion
class AMF_ModuleTestCase(AMF_BaseTestCase):
"""Abstract class for testing a student's file.
Class attributes
----------------
error_message_log : str
Filepath for the error message log (CSV file).
indent : str
Used for indentation of error message reporting.
input_module_name : str
Name of the imported student module (input_filename with ".py" suffix
removed).
pycodestyle_issues_to_ignore : Container
Contains the pycodestyle error and warning codes to ignore. Used in
test_pycodestyle.
Abstract class attributes
-------------------------
allowed_imports : Collection of str
Lists the names (str) of allowed modules imports in the student's
submission. Allowing a module/package will allow all submodules to be
imported too.
input_filename : str
The filename for the student's submission. Should be in the same folder
as the test file.
input_test_filename : str
The filename for the unit test file. Should be in the same folder as
the student's submission.
Examples
--------
To test the signature of
def f(a, b=2, *, c, d="foo"):
...
use:
expected_signature = {
"a": {"keyword-only": False},
"b": {"keyword-only": False, "default": 2},
"c": {"keyword-only": True},
"d": {"keyword-only": True, "default": "foo"}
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
pass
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
"""Check {self.input_filename} belongs to the same folder."""
if not isfile(self.input_filename):
self.fail(
(
f"Cannot find {self.input_filename} in this folder. "
"Please ensure your solution is placed within the same "
f"folder as {self.input_test_filename} and/or rename your "
f"solution file to {self.input_filename}.",
),
{0},
)
def test_execution(self):
"""Check {self.input_filename} is executable."""
execution_failed = False
try:
import_module(self.input_module_name)
except Exception as exception:
execution_failed = True
lines = format_exception(exception)
n_lines = len(lines)
i = 0
search_string = abspath(self.input_filename).casefold()
while i < n_lines:
if search_string in lines[i].casefold():
break
i += 1
if execution_failed:
self.fail(
(
f"Cannot import {self.input_filename}. Please review the "
"error message below:",
"".join(lines[i:]),
),
{0},
)
def test_imports(self):
"""Check imports in {self.input_filename}."""
with open(self.input_filename, encoding="utf-8") as student_file:
student_ast = ast_parse(student_file.read(), self.input_filename)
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
+ ", ".join(sorted(student_imported_modules -
self.allowed_imports))
+ ".\n",
"Only the following modules can be imported:",
self.indent + ", ".join(sorted(self.allowed_imports)) + ".",
),
{0, 2},
)
def test_pycodestyle(self):
"""Check {self.input_filename} for PEP 8 issues."""
with TemporaryFile("w+") as temp_file:
sys.stdout = temp_file
style = StyleGuide()
style_check_result = style.check_files((self.input_filename,))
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
if not style_check_result.messages.keys() <=
self.pycodestyle_issues_to_ignore:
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
# endregion
class AMF_CallableBaseTestCase(AMF_BaseTestCase):
"""Abstract class for testing a callable in a student's file.
Class attributes
----------------
error_message_log : str
Filepath for the error message log (CSV file).
indent : str
Used for indentation of error message reporting.
input_module_name : str
Name of the imported student module (input_filename with ".py" suffix
removed).
numpydoc_errors_to_ignore : str
Contins the numpydoc error codes to ignore. Used in
test_numpydoc.
Abstract class attributes
-------------------------
callable_name : str
Name of the callable to be tested in the student's file.
expected_output_type : type or
Type of the expected output. Used in test_function_output.
expected_signature : dict
This is an abstract attribute/property which specifies the expected
function/class signature. The keys are parameters (str) and the values
are dictionaries, which must contain a "keyword-only":bool item
(specifying whether this parameter should be keyword-only), and an
optional "default" key whose value is the expected default item. This
attribute is checked in test_function_signature. The insertion order
for the non-keyword-only parameters also specifies the expected order
of these parameters.
input_filename : str
The filename for the student's submission. Should be in the same folder
as the test file.
input_test_filename : str
The filename for the unit test file. Should be in the same folder as
the student's submission.
invalid_inputs : Collection
The inputs for testing the callable which should raise exceptions.
Should consist of (p_args, k_args) pairs, where p_args is a Sequence of
positional arguments, and k_args is a dictionary of
keyword-argument:value pairs. Used by test_function_errors.
Examples
--------
To test the signature of
def f(a, b=2, *, c, d="foo"):
...
use:
expected_signature = {
"a": {"keyword-only": False},
"b": {"keyword-only": False, "default": 2},
"c": {"keyword-only": True},
"d": {"keyword-only": True, "default": "foo"}
}
"""
# Class attributes
# region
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
pass
@property
@abstractmethod
def expected_output_type(self):
pass
@property
@abstractmethod
def expected_signature(self):
pass
@property
@abstractmethod
def inputs_and_outputs(self):
pass
@property
@abstractmethod
def invalid_inputs(self):
pass
# endregion
# Test methods
# region
def test_numpydoc(self):
"""Check {self.callable_name} docstring."""
numpydoc_errors = [
list(error)
for error in validate(f"{self.input_module_name}.{self.callable_name}")
[
"errors"
]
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
for i, line in enumerate("{}: {}".format(*error).splitlines()):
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
# endregion
class AMF_FunctionTestCase(AMF_CallableBaseTestCase):
"""Abstract class for testing a function in a student's file.
Class attributes
----------------
check_output_isclose : bool
Indicates whether numerical output types should be compared with
expected output with a tolerance, using math.isclose. Setting to False
enforces exact checks.
check_output_type : bool
Indicates whether the output types should be checked.
error_message_log : str
Filepath for the error message log (CSV file).
indent : str
Used for indentation of error message reporting.
input_module_name : str
Name of the imported student module (input_filename with ".py" suffix
removed).
numpydoc_errors_to_ignore : str
Contins the numpydoc error codes to ignore. Used in
test_numpydoc.
Abstract class attributes
-------------------------
callable_name : str
The name of the function being tested in the student's file.
expected_output_type : type or
Type of the expected output. Used in test_function_output.
expected_signature : dict
This is an abstract attribute/property which specifies the expected
function signature. The keys are parameters (str) and the values are
dictionaries, which must contain a "keyword-only":bool item (specifying
whether this parameter should be keyword-only), and an optional
"default" key whose value is the expected default item. This attribute
is checked in test_function_signature. The insertion order for the
non-keyword-only parameters also specifies the expected order of these
parameters.
input_filename : str
The filename for the student's submission. Should be in the same folder
as the test file.
inputs_and_outputs : Collection
The (valid) inputs for testing the function. Should consist of (p_args,
k_args, output) triples, where p_args is a Sequence of positional
argumments, and k_args is a dictionary of keyword-argument:value pairs.
Used by test_function_output.
input_test_filename : str
The filename for the unit test file. Should be in the same folder as
the student's submission.
invalid_inputs : Collection
The inputs for testing the function which should raise exceptions.
Should consist of (p_args, k_args) pairs, where p_args is a Sequence of
positional arguments, and k_args is a dictionary of
keyword-argument:value pairs. Used by test_function_errors.
Examples
--------
To test the signature of
def f(a, b=2, *, c, d="foo"):
...
use:
expected_signature = {
"a": {"keyword-only": False},
"b": {"keyword-only": False, "default": 2},
"c": {"keyword-only": True},
"d": {"keyword-only": True, "default": "foo"}
}
"""
# Class attributes
# region
check_output_isclose = True
check_output_type = True
# endregion
# Test methods
# region
def test_function_exists(self):
"""Check {self.callable_name} belongs to {self.input_filename}."""
student_solution = import_module(self.input_module_name)
if not hasattr(student_solution, self.callable_name):
self.fail(
(
f"Cannot find {self.callable_name} function in "
f"{self.input_filename}. Check the spelling of your "
"function, including capitalisation.",
),
{0},
)
student_function = getattr(student_solution, self.callable_name)
if not isfunction(student_function):
self.fail(
(
f"{self.callable_name} is not a function in "
f"{self.input_filename}:",
f"{self.indent}{self.callable_name}={student_function}.",
),
{0, 1},
)
def test_function_signature(self):
"""Check {self.callable_name} signature."""
student_solution = import_module(self.input_module_name)
student_signature = signature(getattr(student_solution,
self.callable_name))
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
if set(student_keyword_only_parameters) !=
expected_keyword_only_parameters:
if (
extra_keyword_only_parameters := student_keyword_only_parameters
- expected_keyword_only_parameters
):
lines.append("The following parameters should not be keyword-only:")
n_extra_keyword_only_parameters =
len(extra_keyword_only_parameters)
for i, extra_keyword_only_parameter in enumerate(
extra_keyword_only_parameters
):
suffix = "." if i == n_extra_keyword_only_parameters - 1 else
","
lines.append(self.indent + extra_keyword_only_parameter +
suffix)
lines.append("\n")
if (
extra_non_keyword_only_parameters :=
expected_keyword_only_parameters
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
"." if i == n_extra_non_keyword_only_parameters - 1 else
","
)
lines.append(
self.indent + extra_non_keyword_only_parameter + suffix
)
lines.append("\n")
elif (
student_non_keyword_only_parameters !=
expected_non_keyword_only_parameters
):
lines.append(
"The non-keyword-only parameters are in the incorrect order. "
"Check the assignment instructions."
)
if lines:
self.fail(lines, set(range(len(lines))))
# Check default values
parameter_default_errors = {"missing": [], "unexpected": [], "incorrect":
[]}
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
self.indent + arg + f" (default={student_default})" +
suffix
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
"""Check {self.callable_name} output."""
student_solution = getattr(
import_module(self.input_module_name), self.callable_name
)
call_failed = False
for p_args, k_args, expected_output in self.inputs_and_outputs:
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
if isinstance(expected_output, Template):
expected_output = expected_output.realise
arguments = list(map(str, p_args)) + [
f"{arg}={repr(value)}" for arg, value in k_args.items()
]
call_string = (
f"{self.indent}{self.callable_name}(" + ", ".join(arguments) + ")"
)
try:
with redirect_stdout(StringIO()) as student_print_output:
student_output = student_solution(*p_args, **k_args)
except Exception as exception:
call_failed = True
lines = format_exception(exception)
n_lines = len(lines)
i = 0
search_string = abspath(self.input_filename).casefold()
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
if student_output is None and expected_output is not None:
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
student_print_output.getvalue().strip(),
self.indent
),
]
)
self.fail(fail_messages, {0, 2})
if self.check_output_type and not isinstance(
student_output, self.expected_output_type
):
self.fail(
(
f"{self.callable_name} does not return the expected "
"type for the following call:",
f"{call_string} == {student_output}",
),
{0},
)
if self.check_output_isclose:
if not isclose(student_output, expected_output):
self.fail(
(
f"{self.callable_name} output is not close to the "
"correct value for the following call:",
f"{call_string} == {student_output}\n",
f"Expected output is {expected_output}.",
),
{0},
)
elif student_output != expected_output:
self.fail(
(
f"{self.callable_name} output is incorrect for the "
"following call:",
f"{call_string} == {student_output}\n",
f"Expected output is {expected_output}.",
),
{0},
)
def test_function_errors(self):
"""Check {self.callable_name} raises errors for invalid inputs."""
student_solution = getattr(
import_module(self.input_module_name), self.callable_name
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
# endregion
class AMF_ClassTestCase(AMF_CallableBaseTestCase):
"""Abstract test case for inheritance, instantiation, and attributes.
Class attributes
----------------
error_message_log : str
Filepath for the error message log (CSV file).
indent : str
Used for indentation of error message reporting.
input_module_name : str
Name of the imported student module (input_filename with ".py" suffix
removed).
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
"default" key whose value is the expected default item. This attribute
is checked in test_function_signature. The insertion order for the
non-keyword-only parameters also specifies the expected order of these
parameters.
input_filename : str
The filename for the student's submission. Should be in the same folder
as the test file.
inputs_attributes_properties : Collection
Should consist of triples (p_args, k_args, attribute_data, properties),
where p_args and k_args are the positional and keyword arguments for
the class' __init__ method, attribute_data is a dictionary with
attribute names (str) as keys and corresponding values for this
instance created from the provided arguments, and properties is a
Container of attribute names which should be properties. The values can
be Templates, which will be realised before comparison with student's
solution.
input_test_filename : str
The filename for the unit test file. Should be in the same folder as
the student's submission.
invalid_inputs : dict
The keys are method names (str) and valuese are the inputs for testing
the method which should raise exceptions, which should consist of
(p_args, k_args) pairs, where p_args is a Sequence of positional
arguments, and k_args is a dictionary of keyword-argument:value pairs.
Used by test_method_errors.
Examples
--------
To test the signature of
class C:
def __init__(self, a, b=2, *, c, d="foo"):
...
use:
expected_signature = {
"a": {"keyword-only": False},
"b": {"keyword-only": False, "default": 2},
"c": {"keyword-only": True},
"d": {"keyword-only": True, "default": "foo"}
}
"""
# Properties
# region
@property
@abstractmethod
def expected_bases(self):
pass
@property
@abstractmethod
def expected_properties(self):
pass
@property
@abstractmethod
def inputs_attributes_properties(self):
pass
# endregion
# Test methods
# region
def test_attributes_properties(self):
"""Check {self.callable_name} attributes and properties."""
student_class = getattr(
import_module(self.input_module_name), self.callable_name
)
# Check attribute/property values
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
"""Test {self.class_name} parent classes."""
expected_bases = tuple(
base.realised if isinstance(base, Template) else base
for base in self.expected_bases
)
if expected_bases == ():
expected_bases = (object,)
student_solution = import_module(self.input_module_name)
student_class = getattr(student_solution, self.callable_name)
if student_class.__bases__ != expected_bases:
self.fail(
(
f"{self.callable_name} does not have the correct parents."
"Check the assignment instructions."
),
{0},
)
def test_class_errors(self):
"""Check {self.callable_name} raises errors for invalid inputs."""
student_solution = getattr(
import_module(self.input_module_name), self.callable_name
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
"""Check {self.callable_name} belongs to {self.input_filename}."""
student_solution = import_module(self.input_module_name)
if not hasattr(student_solution, self.callable_name):
self.fail(
(
f"Cannot find {self.callable_name} class in "
f"{self.input_filename}. Check the spelling of your "
"function, including capitalisation.",
),
{0},
)
student_class = getattr(student_solution, self.callable_name)
if not isclass(student_class):
self.fail(
(
f"{self.callable_name} is not a class in "
f"{self.input_filename}:",
f"{self.indent}{self.callable_name}={student_class}.",
),
{0, 1},
)
def test_class_signature(self):
"""Check {self.callable_name} signature."""
student_solution = import_module(self.input_module_name)
student_signature = signature(getattr(student_solution,
self.callable_name))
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
if set(student_keyword_only_parameters) !=
expected_keyword_only_parameters:
if (
extra_keyword_only_parameters := student_keyword_only_parameters
- expected_keyword_only_parameters
):
lines.append("The following parameters should not be keyword-
only:")
n_extra_keyword_only_parameters =
len(extra_keyword_only_parameters)
for i, extra_keyword_only_parameter in enumerate(
extra_keyword_only_parameters
):
suffix = "." if i == n_extra_keyword_only_parameters - 1 else
","
lines.append(self.indent + extra_keyword_only_parameter +
suffix)
lines.append("\n")
if (
extra_non_keyword_only_parameters :=
expected_keyword_only_parameters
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
"." if i == n_extra_non_keyword_only_parameters - 1 else
","
)
lines.append(
self.indent + extra_non_keyword_only_parameter + suffix
)
lines.append("\n")
elif (
student_non_keyword_only_parameters !=
expected_non_keyword_only_parameters
):
lines.append(
"The non-keyword-only parameters are in the incorrect order. "
"Check the assignment instructions."
)
if lines:
self.fail(lines, set(range(len(lines))))
# Check default values
parameter_default_errors = {"missing": [], "unexpected": [], "incorrect":
[]}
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
self.indent + arg + f" (default={student_default})" +
suffix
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
# endregion
class AMF_MethodTestCase(AMF_CallableBaseTestCase):
"""Abstract class for testing class instantiation in a student's file.
Class attributes
----------------
check_decoration : bool
Indicates whether method decoration should be check.
check_output_isclose : bool
Indicates whether numerical output types should be compared with
expected output with a tolerance, using math.isclose. Setting to False
enforces exact checks.
check_output_type : bool
Indicates whether the output types should be checked.
error_message_log : str
Filepath for the error message log (CSV file).
expected_decoration : {classmethod, staticmethod, None}
Expected decoration of method. None indicates no decoration.
indent : str
Used for indentation of error message reporting.
input_module_name : str
Name of the imported student module (input_filename with ".py" suffix
removed).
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
"default" key whose value is the expected default item. This attribute
is checked in test_function_signature. The insertion order for the
non-keyword-only parameters also specifies the expected order of these
parameters.
input_filename : str
The filename for the student's submission. Should be in the same folder
as the test file.
inputs_and_outputs : Collection
The (valid) inputs for testing the method. Should consist of
(init_p_args, init_k_args, method_p_args, method_k_args, output)
quintiles, where init_p_args, method_p_args are Sequences of positional
argumments for the class' __init__ and method respectively,
init_k_args, method_k_args are dictionary of keyword-argument:value
pairs for __init__ and method respectively, and output is the expected
output of the function. Used by test_method_output.
input_test_filename : str
The filename for the unit test file. Should be in the same folder as
the student's submission.
invalid_inputs : dict
The keys are method names (str) and valuese are the inputs for testing
the method which should raise exceptions, which should consist of
(p_args, k_args) pairs, where p_args is a Sequence of positional
arguments, and k_args is a dictionary of keyword-argument:value pairs.
Used by test_method_errors.
Examples
--------
To test the signature of
class C:
def __init__(self, a, b=2, *, c, d="foo"):
...
use:
expected_signature = {
"a": {"keyword-only": False},
"b": {"keyword-only": False, "default": 2},
"c": {"keyword-only": True},
"d": {"keyword-only": True, "default": "foo"}
}
"""
# Class attributes
# region
check_decoration = True
check_output_isclose = True
check_output_type = True
expected_decoration = None
# endregion
# Properties
# region
@property
def class_name(self):
return self.callable_name.split(".", 1)[0]
@property
def method_name(self):
return self.callable_name.split(".", 1)[1]
# endregion
# Test methods
# region
def test_method_exists(self):
"""Check {self.method_name} is a method in {self.class_name}."""
student_solution = import_module(self.input_module_name)
if hasattr(student_solution, self.class_name):
student_class = getattr(student_solution, self.class_name)
if hasattr(student_class, self.method_name):
student_method = getattr(student_class, self.method_name)
else:
self.fail(
(
f"Cannot find {self.method_name} method in "
f"{self.input_module_name}.{self.class_name}. Check "
"the spelling of your method, including "
"capitalisation."
),
{0},
)
else:
self.fail(
(
f"Cannot find {self.class_name} class in "
f"{self.input_filename}. Check the spelling of your class,"
" including capitalisation.",
),
{0},
)
if not isfunction(student_method):
self.fail(
(
f"{self.method_name} is not a method in "
f"{self.class_name} in {self.input_filename}:",
f"{self.indent}{self.method_name}={student_method}.",
),
{0, 1},
)
def test_method_signature(self):
"""Check {self.callable_name} signature."""
student_solution = import_module(self.input_module_name)
student_signature = signature(getattr(student_solution,
self.callable_name))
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
if set(student_keyword_only_parameters) !=
expected_keyword_only_parameters:
if (
extra_keyword_only_parameters := student_keyword_only_parameters
- expected_keyword_only_parameters
):
lines.append("The following parameters should not be keyword-
only:")
n_extra_keyword_only_parameters =
len(extra_keyword_only_parameters)
for i, extra_keyword_only_parameter in enumerate(
extra_keyword_only_parameters
):
suffix = "." if i == n_extra_keyword_only_parameters - 1 else
","
lines.append(self.indent + extra_keyword_only_parameter +
suffix)
lines.append("\n")
if (
extra_non_keyword_only_parameters :=
expected_keyword_only_parameters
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
"." if i == n_extra_non_keyword_only_parameters - 1 else
","
)
lines.append(
self.indent + extra_non_keyword_only_parameter + suffix
)
lines.append("\n")
elif (
student_non_keyword_only_parameters !=
expected_non_keyword_only_parameters
):
lines.append(
"The non-keyword-only parameters are in the incorrect order. "
"Check the assignment instructions."
)
if lines:
self.fail(lines, set(range(len(lines))))
# Check default values
parameter_default_errors = {"missing": [], "unexpected": [], "incorrect":
[]}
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
self.indent + arg + f" (default={student_default})" +
suffix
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
"""Check {self.callable_name} outputs."""
student_solution = getattr(
import_module(self.input_module_name), self.callable_name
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
expected_output,
) in self.inputs_and_outputs:
init_p_args = tuple(
init_p_arg.realised if isinstance(init_p_arg, Template) else
init_p_arg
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
if isinstance(expected_output, Template):
expected_output = expected_output.realised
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
student_output = student_method(*method_p_args,
**method_k_args)
except Exception as exception:
call_failed = True
lines = format_exception(exception)
n_lines = len(lines)
i = 0
search_string = abspath(self.input_filename).casefold()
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
if student_output is None and expected_output is not None:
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
student_print_output.getvalue().strip(),
self.indent
),
]
)
self.fail(fail_messages, {0, 2})
if self.check_output_type and not isinstance(
student_output, expected_output_type
):
self.fail(
(
f"{self.callable_name} does not return the expected "
"type for the following call:",
f"{call_string} == {student_output}",
),
{0},
)
if self.check_output_isclose:
if not isclose(student_output, expected_output):
self.fail(
(
f"{self.callable_name} output is not close to the "
"correct value for the following call:",
f"{call_string} == {student_output}\n",
f"Expected output is {expected_output}.",
),
{0},
)
elif student_output != expected_output:
self.fail(
(
f"{self.callable_name} output is incorrect for the "
"following call:",
f"{call_string} == {student_output}\n",
f"Expected output is {expected_output}.",
),
{0},
)
def test_method_errors(self):
"""Check {self.callable_name} raises errors for invalid inputs."""
student_solution = getattr(
import_module(self.input_module_name), self.callable_name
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
init_p_arg.realised if isinstance(init_p_arg, Template) else
init_p_arg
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
student_solution = import_module(self.input_module_name)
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
# endregion
# endregion
# Templates
# region
class Template(ABC):
"""Abstraact class for templates.
Abstract properties
-------------------
realised
Realised template.
"""
@property
@abstractmethod
def realised(self):
pass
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
_callable
Object to be called. Can be a Template.
*p_args, **k_args
Arguments for callable when realised. Positional arguments, and
key/values of keyword arguments can be Templates.
Properties
----------
realised
The realised call of the callable, using the realised arguments.
"""
def __init__(self, _callable, *p_args, **k_args):
self._callable = _callable
self.p_args = p_args
self.k_args = k_args
@property
def realised(self):
callable_ = self._callable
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
# endregion
# Test runner
# region
class AMF_TestRunner:
"""Class for running AMF tests.
Parameters
----------
test_data : Sequence
Each item should be a pair (test_case, dependencies), where test_case
is an AMF_BaseTestCase and dependencies is a Container of
AMF_BaseTestCases.
test_log_filename : str
Path to test log file.
Attributes
----------
test_data : dict
test_log_filename : str
"""
def __init__(self, test_data, test_log_filename):
self.test_data = test_data
self.test_log_filename = test_log_filename
def run(self):
"""Run tests in order, skipping tests with failed dependencies.
Notes
-----
The tests will be run in the insertion order of the test_data
attribute.
"""
n_tests = len(self.test_data)
test_results = {}
stream = StringIO()
text_test_runner = TextTestRunner(
stream, resultclass=AMF_TextTestResult, verbosity=2
)
test_seperator = "." * 70
with open(self.test_log_filename, "w", encoding="utf-8") as test_log_file:
test_log_file.write(f"Tests ran at {datetime.now()}\n\n")
for i, (test_name, (test_case, dependencies)) in enumerate(
self.test_data.items()
):
if unrun_dependencies := dependencies - test_results.keys():
raise RuntimeError(
f"The following dependencies for {test_name} were not run:
"
+ ", ".join(unrun_dependencies)
+ "."
)
if failed_dependencies := tuple(
dependency
for dependency in dependencies
if not test_results[dependency]
):
skip_reason = (
"Unsuccessful dependencies: "
+ ", ".join(sorted(failed_dependencies))
+ "."
)
setattr(
test_case,
test_case._testMethodName,
skip(skip_reason)(
getattr(test_case, test_case._testMethodName)
),
)
test_result = text_test_runner.run(test_case)
print(stream.getvalue(), end="")
test_log_file.write(stream.getvalue())
stream.truncate(0)
stream.seek(0)
if i != n_tests - 1:
print("\n" + test_seperator + "\n")
test_log_file.write("\n" + test_seperator + "\n\n")
test_results[test_name] = test_result.wasSuccessful()
# endregion
if __name__ == "__main__":
# Prevent Spyder's "Reloaded modules" warning
from numbers import Real
from warnings import simplefilter
simplefilter("ignore")
class TestAMF0(AMF_ModuleTestCase, AMF_FunctionTestCase):
"""Test student's submission for Assessment 0."""
allowed_imports = frozenset(("math", "statistics"))
callable_name = "black_scholes_call_value"
expected_output_type = Real
expected_signature = {
"exercise_price": {"keyword-only": False},
"maturity_time": {"keyword-only": False},
"current_price": {"keyword-only": True},
"interest_rate": {"keyword-only": True},
"volatility": {"keyword-only": True},
}
input_filename = "AMF0.py"
inputs_and_outputs = (
(
(237,),
{
"current_price": 192,
"interest_rate": 0.084,
"volatility": 0.14,
"maturity_time": 1.96,
},
11.247404062289604,
),
(
(59, 0.88),
{"current_price": 64, "interest_rate": 0.059, "volatility": 0.23},
10.095530564050335,
),
(
(211,),
{
"current_price": 187,
"interest_rate": 0.014,
"volatility": 0.11,
"maturity_time": 1.53,
},
3.6251335498760042,
),
(
(),
{
"current_price": 136,
"interest_rate": 0.075,
"volatility": 0.14,
"exercise_price": 148,
"maturity_time": 0.63,
},
3.8980903155374023,
),
(
(93, 0.54),
{"current_price": 84, "interest_rate": 0.039, "volatility": 0.24},
3.2508254377164363,
),
(
(),
{
"current_price": 160,
"interest_rate": 0.045,
"volatility": 0.2,
"exercise_price": 127,
"maturity_time": 1.58,
},
43.63967162581838,
),
(
(),
{
"current_price": 97,
"interest_rate": 0.063,
"volatility": 0.15,
"exercise_price": 110,
"maturity_time": 0.87,
},
2.7468631363672493,
),
(
(121,),
{
"current_price": 181,
"interest_rate": 0.061,
"volatility": 0.25,
"maturity_time": 0.81,
},
66.10092211585157,
),
(
(163,),
{
"current_price": 83,
"interest_rate": 0.097,
"volatility": 0.33,
"maturity_time": 1.7,
},
2.6232362359354653,
),
(
(),
{
"current_price": 72,
"interest_rate": 0.015,
"volatility": 0.15,
"exercise_price": 81,
"maturity_time": 0.65,
},
0.9333180797078526,
),
)
input_test_filename = "test_AMF0.py"
invalid_inputs = ()
test_data = {
"test_file_exists": (TestAMF0("test_file_exists"), ()),
"test_execution": (TestAMF0("test_execution"), ("test_file_exists",)),
"test_imports": (
TestAMF0("test_imports"),
("test_file_exists", "test_execution"),
),
"test_function_exists": (
TestAMF0("test_function_exists"),
("test_file_exists", "test_execution"),
),
"test_function_signature": (
TestAMF0("test_function_signature"),
("test_file_exists", "test_execution", "test_function_exists"),
),
"test_function_output": (
TestAMF0("test_function_output"),
(
"test_file_exists",
"test_execution",
"test_function_exists",
"test_function_signature",
),
),
"test_pycodestyle": (
TestAMF0("test_pycodestyle"),
("test_file_exists", "test_execution"),
),
"test_numpydoc": (
TestAMF0("test_numpydoc"),
("test_file_exists", "test_execution", "test_function_exists"),
),
}
test_runner = AMF_TestRunner(test_data, "Test log.txt")
test_runner.run()