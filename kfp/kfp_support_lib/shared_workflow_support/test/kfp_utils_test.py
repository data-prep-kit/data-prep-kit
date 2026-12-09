# SPDX-License-Identifier: Apache-2.0
# (C) Copyright IBM Corp. 2024.
# Licensed under the Apache License, Version 2.0 (the “License”);
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#  http://www.apache.org/licenses/LICENSE-2.0
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an “AS IS” BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
################################################################################

from unittest import mock

import pytest
from runtime_utils import KFPUtils
from runtime_utils import kfp_utils


@pytest.mark.parametrize(
    "flag",
    [
        "hf_token",
        "data_s3_cred",
        "api_secret",
        "db_password",
        "access_key",
        "HF_TOKEN",
        "api-key",
        "access-key",
        "private-key",
    ],
)
def test_redact_req_masks_sensitive_flags(flag):
    req = f'python launcher.py --{flag}="super-secret-value" --other="x" '
    redacted = KFPUtils._redact_req(req)
    assert "super-secret-value" not in redacted
    assert f'--{flag}="****"' in redacted
    # non sensitive flag is untouched
    assert '--other="x"' in redacted


@pytest.mark.parametrize(
    "req, secret",
    [
        ('python l.py --api_key=abc123 --x="1" ', "abc123"),  # unquoted
        ("python l.py --hf_token='abc123' --x=\"1\" ", "abc123"),  # single quoted
        ('python l.py --hf_token="ab"c123" --x="1" ', "c123"),  # embedded double quote
        ("python l.py --data_s3_cred=\"{'access_key': 'AK', 'secret_key': 'SK'}\" ", "SK"),  # dict value
        ('python l.py --x="1" --hf_token="abc123"', "abc123"),  # no trailing space
        ("python l.py --hf_token=abc123", "abc123"),  # unquoted, last, no trailing space
    ],
)
def test_redact_req_value_formats(req, secret):
    redacted = KFPUtils._redact_req(req)
    assert secret not in redacted
    assert "****" in redacted


def test_redact_req_does_not_mask_neighbours():
    req = 'python l.py --a="1" --hf_token="t" --b="2" '
    assert KFPUtils._redact_req(req) == 'python l.py --a="1" --hf_token="****" --b="2" '


@pytest.mark.parametrize("flag", ["pii_key_col", "data_s3_config", "doc_id_column", "author"])
def test_redact_req_does_not_over_match(flag):
    req = f'python l.py --{flag}="visible" '
    assert KFPUtils._redact_req(req) == req


def test_redact_req_keeps_non_sensitive_values():
    req = (
        "python launcher.py --data_s3_config=\"{'input_folder': 'a/'}\" "
        "--data_max_files=-1 --cq_tokenizer=codeparrot/codeparrot --flag=True "
    )
    assert KFPUtils._redact_req(req) == req


def test_redact_req_multiple_sensitive_flags():
    req = 'python launcher.py --a_token="t1" --b_password="p1" --c="keep" '
    redacted = KFPUtils._redact_req(req)
    assert "t1" not in redacted and "p1" not in redacted
    assert '--c="keep"' in redacted


@pytest.mark.parametrize("sensitive_key", ["hf_token", "gcls_model_credential", "api-key"])
def test_dict_to_req_rejects_sensitive_parameters(sensitive_key):
    params = {sensitive_key: "hf_abc123", "data_max_files": 5}
    with mock.patch.object(kfp_utils.logger, "info") as log_info:
        with pytest.raises(ValueError) as error:
            KFPUtils.dict_to_req(params, executor="launcher.py")
    assert "hf_abc123" not in str(error.value)
    assert f"--{sensitive_key}" in str(error.value)
    log_info.assert_not_called()


def test_dict_to_req_logs_and_returns_non_sensitive_parameters():
    params = {
        "data_s3_config": "{'input_folder': 'a/'}",
        "data_max_files": 5,
        "cq_tokenizer": "codeparrot/codeparrot",
    }
    with mock.patch.object(kfp_utils.logger, "info") as log_info:
        req = KFPUtils.dict_to_req(params, executor="launcher.py")
    assert "--data_max_files=5" in req
    assert '--cq_tokenizer="codeparrot/codeparrot"' in req
    logged = " ".join(str(c.args[0]) for c in log_info.call_args_list)
    assert "--data_max_files=5" in logged
    assert '--cq_tokenizer="codeparrot/codeparrot"' in logged
