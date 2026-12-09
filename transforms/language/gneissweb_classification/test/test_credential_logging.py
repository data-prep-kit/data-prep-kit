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

from argparse import ArgumentParser
from unittest import mock

from dpk_gneissweb_classification.transform import (
    ClassificationTransformConfiguration,
    cli_prefix,
    model_credential_cli_param,
)


SECRET = "hf_super_secret_token_value"


def _apply(extra_args: list[str]) -> tuple[ClassificationTransformConfiguration, str]:
    config = ClassificationTransformConfiguration()
    parser = ArgumentParser()
    config.add_input_params(parser)
    args = parser.parse_args(
        [
            f"--{cli_prefix}model_file_name",
            "['m.bin']",
            f"--{cli_prefix}model_url",
            "['org/model']",
        ]
        + extra_args
    )
    with mock.patch.object(config.logger, "info") as log_info:
        assert config.apply_input_params(args)
    logged = " ".join(str(c.args[0]) for c in log_info.call_args_list)
    return config, logged


def test_credential_is_not_logged():
    config, logged = _apply([f"--{model_credential_cli_param}", SECRET])
    assert SECRET not in logged
    assert "****" in logged
    # the real value must still be available to the transform
    assert config.params[model_credential_cli_param] == SECRET


def test_no_credential_nothing_to_mask():
    _, logged = _apply([])
    assert "****" not in logged
