# -*- encoding: utf-8 -*-

"""
The application is designed to be source agnostic - meaning a remote
source which supports ``git`` document hosting and has a REST API to
fetch data using :mod:`requests` is supported.

.. code-block:: python

    print([member.name for member in ValidSources]) # suported sources
    >> ['GITHUB', ...]

    # alternatively, get valid sources using cli::
    polyskills --help
    >> ...
    >> Supported Sources: [('GITHUB', 'https://www.github.com/'), ...]
"""

import os
import re
import abc
import shutil
import tarfile

import tempfile
import requests

from enum import Enum
from pathlib import Path
from urllib.parse import quote
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from polyskills import __version__
from polyskills.error.exceptions import (
    ValidationError, RemoteError, ExtractionError
)

# ! security limits guarding the remote download / extraction pipeline
# ? the compressed download is capped to bound disk usage, and the
# ? cumulative uncompressed size is capped to defang gzip / tar bombs
_CHUNK_SIZE : int = 1 << 14
_MAX_ARCHIVE_BYTES : int = 100 * (1 << 20)
_MAX_EXTRACT_BYTES : int = 500 * (1 << 20)

# ? upper bound on REST pagination so a misbehaving / hostile server
# ? cannot keep the client looping over an endless `next` link chain
_MAX_PAGES : int = 100

# ? request timeouts (seconds) and the User-Agent advertised to the
# ? remote REST API so the client is identifiable in the server logs
_REQUEST_TIMEOUT : int = 30
_DOWNLOAD_TIMEOUT : int = 60
_USER_AGENT : str = f"polyskills/{__version__}"


class ValidSources(Enum):
    GITHUB = "https://www.github.com/"


@dataclass(frozen = True)
class SourceControl:
    """
    Additional parameters for remote source data control. These are
    typically for advanced users.

    :type  pagination: int
    :param pagination: A pagination parameter controls how manye
        results are returned in one page for a ``GET`` request from
        ``https://api.github.com/repos/{owner}/{repo}/tags/`` (same
        can be applicable for other websites). Defaults to 100, which
        is the maximum value allowed.

    :type  token: Optional[str]
    :param token: A authorization token to access the remote URL, this
        value is discouraged to be used in a production system.

    :type  verify: Union[bool, str]
    :param verify: TLS verification forwarded verbatim to every
        :func:`requests.get` call. ``True`` (default) uses the standard
        trust store and honours the ``REQUESTS_CA_BUNDLE`` /
        ``SSL_CERT_FILE`` environment overrides, a string pins a CA
        bundle path, and ``False`` disables verification entirely
        (discouraged, exposed via the ``--no-verify`` CLI flag).

    Each parameter should be available as a CLI command for dynamic
    control which sets the data class defaults during runtime.
    """

    pagination : int = 100

    # ? Token Attribute: Useful only in testing environment
    token : Optional[str] = None

    # ? TLS verification policy forwarded to every remote request;
    # ? defaults to secure verification, see the param docstring above
    verify : Union[bool, str] = True


class SourceManager(abc.ABC):
    """
    A source manager, which accepts the remote source and returns all
    the default values along with data checks and other valid values.

    :type  source: ValidSources
    :param source: Any valid data source which is supported by the
        module - this is an enumeration object.

    :type  controller: SourceControl
    :param controller: A data class to control the remote URL (REST
        API) for page content, etc. Check the individual control using
        :class:`SourceControl` documentation.
    """

    def __init__(self, source : ValidSources, control : SourceControl) -> None:
        self.source = source
        self.control = control


    @property
    @abc.abstractmethod
    def remotePattern(self) -> re.Pattern:
        """
        Returns the cached compiled regex for the active source. Used
        by ``detectSource()`` (to recognise a URL) and ``getSlug()``
        (to extract ``owner``/``repository`` named groups).
        """

        pass


    def getSlug(self, remote : str) -> Tuple[str, str]:
        """
        Internally checks the remote URL and returns the slug values
        to form the REST API endpoint - namely the ``owner`` and the
        ``repository`` tag.

        .. code-block:: python

            manager = SourceManager(
                ValidSources = ValidSources.GITHUB,
                ...
            )

            owner, repository = manager.getSlug(
                remote = "https://github.com/PyUtility/polyskills"
            )

            print(owner, repository)
            >> PyUtility, polyskills
            print(manager.remoteAPI.format(
                owner = owner, repository = repository
            ))
            >> ...api.github.com/repos/PyUtility/polyskills/tags?...

        :raises ValidationError: If the remote URL does not match the
            regular expression pattern supported by the module.
        """

        matches = self.remotePattern.match(remote)

        if not matches:
            raise ValidationError(
                f"Not a Valid URL: {remote}, or Not Supported."
            )

        return (matches.group("owner"), matches.group("repository"))


    @staticmethod
    def _sourcePath(source : Union[str, Path]) -> str:
        """
        Convert ``source`` to the POSIX path it has inside the remote
        repository. A leading ``./`` and outer slashes are dropped,
        while the dot of a folder such as ``.claude`` is kept.

        :type  source: Union[str, Path]
        :param source: Directory on the remote, relative to the root of
            the repository.

        :raises ValidationError: If ``source`` starts above the root of
            the repository, as ``../skills`` does.

        :rtype:   str
        :returns: The path without a leading ``./``, which is empty for
            the root of the repository.
        """

        path = Path(str(source)).as_posix()

        if path == ".." or path.startswith("../"):
            raise ValidationError(
                f"Source `{source}` is outside the remote repository."
            )

        return "" if path == "." else path.strip("/")


    @property
    @abc.abstractmethod
    def remoteAPI(self) -> str:
        """
        Return the REST API endpoint formatted with slug values (and
        additional controls) such that concrete methods can directly
        invoke to get the remote content using :func:`requests.get`
        method.
        """

        pass


    @property
    @abc.abstractmethod
    def headers(self) -> Dict[str, str]:
        """
        Returns the valid list of headers which are required by the
        REST API of the version control source.
        """

        pass


    def get(self, remote : str, mode : str = "tags", **kwargs) -> Any:
        """
        Get is a concrete method that fetches data from the remote
        source to fetch underlying extensions (skills, agents, etc.)
        and also get other informations like ``tags``, ``commits``,
        which can be used to get the exact version of the extensions
        from the remote source.

        :type  remote: str
        :param remote: Remote URI where the code is hosted. Based on
            the data source, the REST API endpoints are internally
            generated (if exists) or method is exposed.

        :type  mode: str
        :param mode: Typical endpoint based on which the data is to
            be fetched from the remote source, defaults to ``tags``
            which fetches the ``git tag`` from the system.

        **Keyword Arguments**

        The keyword arguments are defined based on the requirement of
        the ``mode`` attribute. Each mode has a particular set of
        optional control requirements as below.

            * MODE: ``tags`` - Fetches the tags from the remote
                repository. This is particularly useful to fetch the
                extensions for a particular version. Accepted keyword
                arguments are:

                - **prefix** (*str*) - This is created to
                    provide a backward compatibility for the initial
                    version (https://pypi.org/project/polyskills/1.0.0/)
                    of the module. Defaults to ``None`` which returns
                    everything.

            * MODE: ``extensions`` - Method to get the extension from
                the remote repository. An extension for LLM tool can
                be ``skills``, ``agents``, etc. which are available.

                - **name** (*str*) - Name of the extension, this is
                    a required value, raises assertion error if None.

                - **source** (*str*) - Directory from where the
                    extension is available. The default value is the
                    `./skills` directory, and should be controlled
                    by the managers.

                - **destination** (*str*) - Destination directory to
                    flush the extension content, defaults to local.

                - **version** (*str*) - Specify the exact version (tags,
                    commit hash) to fetch the extension details. This
                    defaults to ``master`` that is the latest content
                    from the repository. (TODO)

                - **formatter** (*Callable*) - Reserved hook for the
                    planned skill-to-prompt conversion used by non
                    Agent-Skills tools. It is forwarded end-to-end but
                    is a no-op today (never invoked); kept so the public
                    contract is stable when the feature lands.
        """

        prefix : Optional[str] = kwargs.get("prefix", None)

        # positional arguments to fetch extensions from remote
        name : Optional[str] = kwargs.get("name", None)
        library : Optional[str] = kwargs.get("library", "skills")

        # generate the source, destination directory defaults
        source : Optional[Path] = kwargs.get(
            "source", Path(f"./{library}").as_posix()
        )
        destination : Optional[Path] = kwargs.get(
            "destination", Path(f"./{library}/{name}")
        )

        # todo: optional keyword argument to refine further control
        version : Optional[str] = kwargs.get("version", "master")
        formatter : Optional[Callable] = kwargs.get(
            "formatter", lambda : None
        )
        exists : str = kwargs.get("exists", "fail")

        # list of supported modes; keyword arguments control
        # always use lower case naming for modes; in-built control
        mode = mode.lower()
        supported = ["tags", "extensions", "list"]
        if mode not in supported:
            raise ValidationError(
                f"Mode = `{mode}` is not in {supported}."
            )

        # ! validate that positional required arguments are available
        # only enforced for the ``extensions`` mode where they are used
        # ! raised explicitly (not ``assert``) so the checks survive a
        # ! ``python -O`` optimised run where assertions are stripped
        if mode == "extensions":
            if name is None:
                raise ValidationError("Extension name cannot be null.")
            if library is None:
                raise ValidationError(
                    f"Library cannot be null, supported are {supported}."
                )

        if mode == "list":
            if library is None:
                raise ValidationError(
                    f"Library cannot be null, supported are {supported}."
                )

        # lazy dispatch: only the requested branch is invoked
        methods : Dict[str, Callable[[], Any]] = dict(
            tags = lambda : self._getTags(remote, prefix = prefix),
            extensions = lambda : self._getExtensions(
                remote, name, source, destination, # type: ignore[arg-type]
                version, formatter, exists # type: ignore[arg-type]
            ),
            list = lambda : self._listExtensions(
                remote, source, version # type: ignore[arg-type]
            ),
        )

        return methods[mode]() # return the underlying assets


    def resolveCommit(
        self, remote : str, version : str = "master", **kwargs
    ) -> Optional[str]:
        """
        Resolve ``version`` (a tag, branch, or SHA) to the concrete
        commit SHA it points at on the remote.

        The base implementation returns ``None``; providers that can
        cheaply resolve a reference to a commit SHA override this so
        the tracking database can record the exact commit a fetch
        landed on. Returning ``None`` is always acceptable and simply
        leaves the recorded SHA empty - resolution is never required
        for a fetch to succeed.

        :type  remote: str
        :param remote: Remote URL forwarded to the provider.

        :type  version: str
        :param version: The tag, branch, or SHA to resolve.

        :rtype:   Optional[str]
        :returns: The resolved commit SHA, or ``None`` when it cannot
            be determined.
        """

        return None


    @abc.abstractmethod
    def _getTags(
        self, remote : str, prefix : Optional[str] = None
    ) -> List[str]:
        """
        Get the valid list of tags with an optional compatibility for
        the https://pypi.org/project/polyskills/1.0.0/ release.
        """

        pass


    @abc.abstractmethod
    def _getExtensions(
        self, remote : str, name : str, source : Path,
        destination : Path, version : str = "master",
        formatter : Optional[Callable] = lambda : None
    ) -> None:
        """
        Get the underlying assets from the "source" directory and
        flush the content to the "destination" directory. In addition,
        if any additional parsing is required by the LLM tool then
        the content should be processed accordingly.
        """

        pass


    @abc.abstractmethod
    def _listExtensions(
        self, remote : str, source : Path, version : str = "master"
    ) -> List[str]:
        """
        List the immediate child directory names available under the
        ``source`` directory of the remote at the given ``version``.

        Each child directory typically corresponds to one extension
        (a skill, an agent, etc.) packaged per the Agents Skills
        [https://agentskills.io/home] standards.

        :rtype:   List[str]
        :returns: Sorted list of directory names. Files at the
            ``source`` root are intentionally excluded.
        """

        pass


    @property
    def _token(self) -> Optional[str]:
        """
        Get the authorization token (if any) for the remote URI, which
        is typically required for private repository.

        :NOTE: Authorization token can be passed to the module either
        by providing the value from environment variable (please set
        ``POLYSKILLS_REMOTE_TOKEN``) which has the highest priority,
        or by setting the value to :attr:`SourceControl.token` which
        is also available as ``--token`` parameter from CLI (the
        later is discouraged). If both the value is provided then the
        environment value is prioritized without an error.
        """

        return os.environ.get(
            "POLYSKILLS_REMOTE_TOKEN", self.control.token
        )


class GithubManager(SourceManager):
    """
    A concrete method to manage remote repository hosted at the
    https://www.github.com/ that hosts extensions for LLM tools.

    :type  control: SourceControl
    :param control: Source control parameter for remote hosts
        connection and to control the ``GET`` requests for the REST
        API endpoints.
    """

    def __init__(self, control : SourceControl = SourceControl()) -> None:
        super().__init__(source = ValidSources.GITHUB, control = control)


    @property
    def remotePattern(self) -> re.Pattern:
        """
        Returns the cached compiled regex for the active source. Used
        by ``detectSource()`` (to recognise a URL) and ``getSlug()``
        (to extract ``owner``/``repository`` named groups). This is
        an explicit pattern for https://github.com/{owner}/{repository}
        with a defined slug groups to build remote.
        """

        return re.compile(
            r"^(?:https?://)?(?:www\.)?github\.com/"
            r"(?P<owner>[^/]+)/(?P<repository>[^/]+?)(?:\.git)?/?$"
        )


    @property
    def remoteAPI(self) -> str:
        """
        Returns the REST API endpoint for GitHub hosted repositories,
        check https://docs.github.com/en/rest for more details.

        :rtype:   str
        :returns: REST API endpoint for GitHub hosted repository with
            positional format options for ``owner``, ``repository``,
            and ``pagination`` control.
        """

        return (
            "https://api.github.com/repos/"
            "{owner}/{repository}/tags?per_page={pagination}"
        )


    @property
    def headers(self) -> Dict[str, str]:
        """
        Returns the valid list of headers which are required by the
        GitHub REST API endpoints.

        :NOTE: The :mod:`requests` strips the ``authorization`` header
        on cross-host redirect, so it is safe to forward the token to
        the tarball endpoint as well - GitHub redirects archive
        downloads to S3 and the token does not follow.
        """

        headers = {
            "accept" : "application/vnd.github+json",
            "X-GitHub-Api-Version" : "2022-11-28",
            "user-agent" : _USER_AGENT,
        }

        if self._token:
            headers["authorization"] = f"Bearer {self._token}"

        return headers


    def _getTags(
        self, remote : str, prefix : Optional[str] = None, **kwargs
    ) -> List[str]:
        """
        Uses the :mod:`requests` to fetch all the tags from the REST
        API with an option to filter the tags based on a prefix.

        :type  prefix: Optional[str]
        :param prefix: A case-sensitive prefix value which filters
            the list of tags. This is a backward compatiblity mode to
            get tags hosted in ``skillName@vX.Y.Z`` format.
        """

        timeout = kwargs.get("timeout", _REQUEST_TIMEOUT)
        owner, repository = self.getSlug(remote = remote)
        remote_url = self.remoteAPI.format(
            owner = owner, repository = repository,
            pagination = self.control.pagination
        )

        tags : List[str] = []

        pages = 0
        while remote_url:
            if pages >= _MAX_PAGES:
                raise RemoteError(
                    f"Tag pagination exceeded the {_MAX_PAGES} page "
                    "safety limit."
                )
            pages += 1

            response = requests.get(
                remote_url, verify = self.control.verify,
                headers = self.headers, timeout = timeout
            )
            response.raise_for_status()

            for item in response.json():
                if prefix and not item["name"].startswith(prefix):
                    continue
                tags.append(item["name"])

            remote_url = response.links.get("next", {}).get("url")

        return tags


    def resolveCommit(
        self, remote : str, version : str = "master", **kwargs
    ) -> Optional[str]:
        """
        Resolve ``version`` to a commit SHA using the GitHub commits
        REST endpoint ``GET /repos/{owner}/{repository}/commits/{ref}``.

        The request sets the ``Accept: application/vnd.github.sha``
        media type so the endpoint returns the 40-character SHA as a
        plain-text body instead of the full commit payload, keeping
        the lookup cheap. TLS verification follows the configured
        :attr:`SourceControl.verify` policy, identical to every other
        remote request, so it is never silently disabled. The call is
        best-effort: any transport or HTTP error yields ``None`` so a
        tracking lookup never raises into the fetch path.

        :type  remote: str
        :param remote: GitHub remote URL.

        :type  version: str
        :param version: Tag, branch, or SHA to resolve, defaults to
            ``master``.

        :rtype:   Optional[str]
        :returns: The resolved commit SHA, or ``None`` on any failure.
        """

        timeout = kwargs.get("timeout", 30)

        try:
            owner, repository = self.getSlug(remote = remote)
        except ValueError:
            return None

        uri = (
            "https://api.github.com/repos/"
            "{owner}/{repository}/commits/{ref}"
        ).format(owner = owner, repository = repository, ref = version)

        headers = dict(self.headers)
        headers["accept"] = "application/vnd.github.sha"

        try:
            response = requests.get(
                uri, verify = self.control.verify,
                headers = headers, timeout = timeout
            )
            response.raise_for_status()
        except requests.RequestException:
            return None

        sha = response.text.strip()
        return sha or None


    def _getExtensions(
        self, remote : str, name : str, source : Path,
        destination : Path, version : str = "master",
        formatter : Optional[Callable] = lambda : None,
        exists : str = "fail"
    ) -> None:
        """
        Flush the content of the extensions from the source directory
        of the remote tarball archive into the destination directory.

        :type  exists: str
        :param exists: Behavior when ``destination`` already exists
            and is non-empty. One of ``fail`` (raises
            :class:`FileExistsError`), ``overwrite`` (replaces
            ``destination`` once the new content is extracted, so a
            failed fetch keeps the old one), or ``merge`` (extracts on
            top of the existing tree, overwriting on conflict).
            Defaults to ``fail``.

        :raises ValidationError: If ``exists`` or ``source`` is not
            valid, or if ``overwrite`` is asked for a ``destination``
            that is a symbolic link.
        """

        if exists not in ("fail", "overwrite", "merge"):
            raise ValidationError(
                f"exists = `{exists}` not in "
                "['fail', 'overwrite', 'merge']."
            )

        owner, repository = self.getSlug(remote = remote)
        uri = (
            "https://api.github.com/repos/"
            "{owner}/{repository}/tarball/{tag}"
        ).format(
            owner = quote(owner, safe = ""),
            repository = quote(repository, safe = ""),
            tag = quote(str(version), safe = "/")
        )

        # path of the extension as it appears inside the archive,
        # underneath the auto-generated <owner>-<repo>-<sha> prefix
        sub = self._sourcePath(source)
        target = f"{sub}/{name}".strip("/") if sub else name
        origin = f"{remote}@{version}"

        destination = Path(destination)
        if destination.is_dir() and any(destination.iterdir()):
            if exists == "fail":
                raise FileExistsError(
                    f"Destination `{destination}` exists and is not empty."
                )
            elif exists == "overwrite":
                self._replaceExtension(
                    uri, name, target, destination, origin
                )
                return None

        destination.mkdir(parents = True, exist_ok = True)
        self._extractExtension(uri, name, target, destination, origin)


    def _replaceExtension(
        self, uri : str, name : str, target : str,
        destination : Path, origin : str
    ) -> None:
        """
        Extract an extension next to ``destination`` and swap the two
        directories only once the extraction is complete.

        The old content is moved aside and deleted last, thus a failed
        download, extraction, or swap leaves it in place. The working
        directory shares the parent of ``destination``, which keeps
        both on one file system, where a move is a plain rename. The
        parameters are those of :meth:`_extractExtension`.

        :raises ValidationError: If ``destination`` is a symbolic link,
            as the swap would replace the link and not its target.
        """

        if destination.is_symlink():
            raise ValidationError(
                f"Destination `{destination}` is a symbolic link and "
                "cannot be overwritten."
            )

        destination = destination.resolve()
        workspace = Path(tempfile.mkdtemp(
            prefix = ".polyskills-", dir = destination.parent
        ))
        staged, previous = workspace / "new", workspace / "old"

        try:
            staged.mkdir()
            self._extractExtension(uri, name, target, staged, origin)

            destination.rename(previous)
            try:
                staged.rename(destination)
            except BaseException:
                previous.rename(destination)
                raise
        finally:
            # ! without a destination the old content could not be moved
            # ! back, and the workspace then holds the only copy of it
            if destination.exists():
                shutil.rmtree(workspace, ignore_errors = True)


    def _extractExtension(
        self, uri : str, name : str, target : str,
        destination : Path, origin : str
    ) -> None:
        """
        Download the archive at ``uri`` and extract the content of one
        extension into an existing directory.

        :type  uri: str
        :param uri: Address of the tarball of the remote repository.

        :type  name: str
        :param name: Name of the extension, used in error messages.

        :type  target: str
        :param target: Path of the extension inside the repository.

        :type  destination: Path
        :param destination: Existing directory that receives the files.

        :type  origin: str
        :param origin: Remote and version as ``<remote>@<version>``,
            used in error messages.

        :raises ExtractionError: If a size limit is exceeded, or if a
            member of the archive escapes ``destination``.

        :raises FileNotFoundError: If the archive is empty or does not
            hold the extension.
        """

        with tempfile.NamedTemporaryFile(
            suffix = ".tar.gz", delete = False
        ) as handle:
            archive_path = Path(handle.name)

            try:
                with requests.get(
                    uri, headers = self.headers, stream = True,
                    verify = self.control.verify,
                    timeout = _DOWNLOAD_TIMEOUT, allow_redirects = True
                ) as response:
                    response.raise_for_status()
                    downloaded = 0
                    for chunk in response.iter_content(
                        chunk_size = _CHUNK_SIZE
                    ):
                        if not chunk:
                            continue
                        downloaded += len(chunk)
                        if downloaded > _MAX_ARCHIVE_BYTES:
                            raise ExtractionError(
                                "Download exceeds the safety limit of "
                                f"{_MAX_ARCHIVE_BYTES} bytes."
                            )
                        handle.write(chunk)
                handle.flush()
                handle.close()

                with tarfile.open(archive_path, mode = "r:gz") as archive:
                    members = archive.getmembers()
                    if not members:
                        raise FileNotFoundError(
                            f"Empty archive for {origin}"
                        )

                    root = members[0].name.split("/", 1)[0]
                    prefix = f"{root}/{target}/"

                    # ! resolve the destination once so every member can
                    # ! be verified to stay inside this subtree below
                    safe_root = destination.resolve()

                    found = False
                    extracted_bytes = 0
                    for member in members:
                        if not member.name.startswith(prefix):
                            continue
                        found = True
                        relative = member.name[len(prefix):]
                        if not relative:
                            continue

                        out_path = destination / relative

                        # ! defend against path traversal - a crafted
                        # ! member may carry '..' segments that escape
                        resolved = (safe_root / relative).resolve()
                        if resolved != safe_root \
                                and safe_root not in resolved.parents:
                            raise ExtractionError(
                                f"Unsafe archive member `{member.name}` "
                                "escapes the destination directory."
                            )

                        if member.isdir():
                            out_path.mkdir(parents = True, exist_ok = True)
                        elif member.isfile():
                            extracted_bytes += max(member.size, 0)
                            if extracted_bytes > _MAX_EXTRACT_BYTES:
                                raise ExtractionError(
                                    "Extraction exceeds the safety limit "
                                    f"of {_MAX_EXTRACT_BYTES} bytes."
                                )
                            out_path.parent.mkdir(
                                parents = True, exist_ok = True
                            )
                            extracted = archive.extractfile(member)
                            if extracted is None:
                                continue
                            with extracted as src_fp, \
                                    open(out_path, "wb") as dst_fp:
                                shutil.copyfileobj(src_fp, dst_fp)
                        # ? symlink / hardlink / device / fifo members
                        # ? are neither dir nor file - skipped on purpose

                    if not found:
                        raise FileNotFoundError(
                            f"Extension `{name}` not found at "
                            f"`{target}` in {origin}"
                        )
            finally:
                try:
                    archive_path.unlink()
                except OSError:
                    pass


    def _listExtensions(
        self, remote : str, source : Path, version : str = "master",
        **kwargs
    ) -> List[str]:
        """
        Lists the immediate sub-directories under ``source`` for a
        GitHub-hosted repository using the Contents REST API endpoint
        ``GET /repos/{owner}/{repo}/contents/{path}?ref={version}``.

        Only entries with ``type == "dir"`` are returned (each such
        directory corresponds to a single extension), and the result
        is sorted alphabetically for deterministic CLI output.
        """

        timeout = kwargs.get("timeout", _REQUEST_TIMEOUT)
        owner, repository = self.getSlug(remote = remote)

        sub = self._sourcePath(source)
        uri = (
            "https://api.github.com/repos/"
            "{owner}/{repository}/contents/{path}?ref={ref}"
        ).format(
            owner = quote(owner, safe = ""),
            repository = quote(repository, safe = ""),
            path = quote(sub, safe = "/"),
            ref = quote(str(version), safe = "")
        )

        response = requests.get(
            uri, verify = self.control.verify,
            headers = self.headers, timeout = timeout
        )
        response.raise_for_status()

        payload = response.json()
        if not isinstance(payload, list):
            raise NotADirectoryError(
                f"Source `{sub}` at {remote}@{version} is not a directory."
            )

        names = [
            item["name"] for item in payload
            if isinstance(item, dict) and item.get("type") == "dir"
        ]

        return sorted(names)
