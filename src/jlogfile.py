from io import *
import io
import os

import exception_utils as eu
from flask.json import jsonify
from applog import log
import applog as applog
import sqlite3
from collections.abc import Set as AbstractSet
from typing import Iterable, Literal, NamedTuple
import time
import filemanager as fm
import traceback
from enum import Enum
import json
import re

JLOG2_0_VERSIONSTR = "2.0"
JLOG2_1_VERSIONSTR = "2.1"


J2_0_LOGS_TIME_STARTED = "time_started"
J2_0_INFO_DATETIME_CREATED = "date_created"
J2_0_LOGS = "Logs"
J2_0_LOGS_COMMIT_ORDER = "commit_order"
J2_0_LABELS = "Labels"
J2_0_LABELS_NAME = "name"
J2_0_LABELS_DESCRIPTION = "description"
J2_0_LABELING = "labeling"
J2_0_LABELING_LOG = "Log"
J2_0_LABELING_LABEL = "label"
# TODO verify that these variables NEVER CHANGE AT RUNTIME TO PREVENT SQL INJECTIONS
# TODO if i am not mistaken sqlite does not allow prepared statement parameters as names for tables r collumns
INFO_TABLE_VERSION_KEY = "version"
# TODO time has been changed to datetime
J2_1_INFO_TIME_UPDATED_TO_2_1_VERSION_KEY = "datetime_updated_to_2.1"
J2_1_INFO_PREV_VERSION_TO_2_1_UPDATE_KEY = "previous_version_to_2.1"
J2_1_INFO_TIME_CREATED_KEY = "datetime_created"
J2_1_LOGS = J2_0_LOGS
J2_1_LOGS_TIME_STARTED = J2_0_LOGS_TIME_STARTED
J2_1_LOGS_COMMIT_ORDER = J2_0_LOGS_COMMIT_ORDER
J2_1_LABELS = J2_0_LABELS
J2_1_LABELING = "labeling"
J2_1_LABELING_LOG = J2_0_LABELING_LOG
J2_1_LABELING_LABEL = J2_0_LABELING_LABEL
J2_1_SUBLABELS = "sublabels"
J2_1_REFERECES_TBL_NM = "references"

NEWEST_JLOG_VERSION = JLOG2_1_VERSIONSTR
NEWEST_JLOG_DESCRIPTION = "a file to write down text"
NEWEST_JLOG_VERSION_LOGS_TABLE_TIME_STARTED_COLLUMN_NAME = J2_1_LOGS_TIME_STARTED


# recieves a transaction

# does not change the state of the database


# returns
# None if it is a valid file in the newest version
# a Exception if it not a valid jlog file
# string with the jlog file if it is a VALID jlog file in the older version
def check_valid_jlog_file_newest_version(f: sqlite3.Cursor) -> Exception | None:
    return __check_valid_jlog_file_version_2_1(f)


# see https://strftime.org/ documentation
__time_UTC_jlog2_0_scheme = "%S:%M:%H:%d:%m:%Y UTC"  # according to the documentation this string constant in length! wich is usefull for reading values!


def __time_UTC_jlog2_0_format(t: time.struct_time = time.gmtime()) -> str:
    return time.strftime(__time_UTC_jlog2_0_scheme, t)


def __jlog2_0_format_time_UTC(time_str: str):
    return time.strptime(time_str, __time_UTC_jlog2_0_scheme)


_time_UTC_jlog2_1_scheme = "%Y-%m-%dT%H:%M:%SZ"  # accoding to strftime documentation this string is of constant length !


def _time_UTC_jlog2_1_format(current_time: time.struct_time = time.gmtime()):
    # implemented according to the following standard
    # YYYY-MM-DDThh:mm:ssZ
    # see: https://www.w3.org/TR/NOTE-datetime
    return time.strftime(_time_UTC_jlog2_1_scheme, current_time)


def _jlog2_1_format_time_UTC(time_str: str):
    return time.strptime(time_str, _time_UTC_jlog2_1_scheme)


# revieces a connection that is already doing a transaction
def check_valid_jlog_file_v2_0(f: sqlite3.Cursor) -> Exception | None:
    try:
        table_check_query1 = """
    CREATE TEMP TABLE needed_tables (
        type TEXT,
        name TEXT,
        tbl_name TEXT,
        rootpage integer,
        sql TEXT
    );
    INSERT INTO needed_tables VALUES 
        ('table','INFO','INFO',2,'CREATE TABLE INFO(key TEXT PRIMARY KEY, value TEXT)'),
        ('table','Logs','Logs',4,'CREATE TABLE Logs(text TEXT, time_started TEXT, duration_sec FLOAT, commit_order INTEGER UNIQUE)'),
        ('table','Labels','Labels',6,'CREATE TABLE Labels(name TEXT, description TEXT)'),
        ('table','labeling','labeling',7,'CREATE TABLE labeling(Log REFERENCES Logs, label REFERENCES Labels)')
    ;
    """
        table_check_query2 = """
    WITH 
    all_tables AS (SELECT * FROM sqlite_master WHERE type = 'table')
    SELECT 
        r.tbl_name as tbl_name, 
        CASE WHEN r.sql = l.sql THEN true ELSE false END as found, 
        CASE WHEN r.sql = l.sql THEN 'success' ELSE ('could not find: ' || r.tbl_name) END as message
        FROM all_tables as l RIGHT OUTER JOIN needed_tables as r ON l.sql = r.sql AND l.tbl_name = r.tbl_name
    ;
    """
        table_checks = (
            f.executescript(table_check_query1).execute(table_check_query2).fetchall()
        )
        estr = None
        for table_check in table_checks:
            if table_check[1] != True:
                estr = f"the table {table_check[0]} could not be found"
                log(0, f"ERROR: {estr}")
        if estr != None:
            return Exception(estr)

        INFO_entries = f.execute("SELECT * FROM INFO").fetchall()
        VERSION_ENTRY_NAME = "version"
        expected_endtries = [
            ("filetype", "jlog file"),
            (VERSION_ENTRY_NAME, JLOG2_0_VERSIONSTR),
            ("description", "a file to write down text"),
        ]
        if len(INFO_entries) < len(expected_endtries):
            estr = f"error in check_valid_jlog_file: we have {len(expected_endtries)} expected entries that need to be present in the jlog file but there where only {len(INFO_entries)} entries in the INFO table of the file"
            log(0, estr)
            return Exception(estr)

        # IMPORTANT STATE VARIABLE DONT FORGET IT WHEN DOING CHANGES
        ok = True
        e = Exception("67")
        file_version = None

        for i in range(0, len(expected_endtries)):
            if INFO_entries[i][0] == VERSION_ENTRY_NAME:
                file_version = INFO_entries[i][1]
                log(0, f"the file says its version is: {file_version}")
                if file_version != JLOG2_0_VERSIONSTR:
                    log(
                        0,
                        f"the version is not the NEWEST ONE which is: {JLOG2_0_VERSIONSTR}!",
                    )
                    ok = False
                    e = Exception(
                        f"the version is not the NEWEST ONE which is: {JLOG2_0_VERSIONSTR}!"
                    )
            if INFO_entries[i] != expected_endtries[i]:
                log(
                    0,
                    f"error expected the {i}th entry in the databases INFO table of the file to be: {expected_endtries[i]} but instead it was {INFO_entries[i]}",
                )
                ok = False
                e = Exception(
                    f"error expected the {i}th entry in the databases INFO table of the file to be: {expected_endtries[i]} but instead it was {INFO_entries[i]}"
                )

        if not ok:
            return e

        # TODO should we also test if the time is in valid format?
        return None
    except Exception as e:
        log(0, "ERROR while checking if valid jlogfile")
        log(0, e)
        raise e


class affinity(Enum):
    # TODO define values
    NOTIMPORTANT = None
    NEEDSNOAFFINITY = ""
    TEXT = "TEXT"
    NUMERIC = "NUMERIC"
    INTEGER = "INTEGER"
    REAL = "REAL"
    BLOB = "BLOB"


def type_to_affintiy(_type: str) -> str:
    # implemented accordin to https://www.sqlite.org/datatype3.html
    if _type == affinity.NEEDSNOAFFINITY.value:
        return affinity.NEEDSNOAFFINITY.value
    if "INT" in _type:
        return affinity.INTEGER.value
    elif re.fullmatch(r"(.*CHAR.*)|(.*CLOB.*)|(.*TEXT.*)", _type):
        return affinity.TEXT.value
    elif "BLOB" in _type:
        return affinity.BLOB.value
    elif re.fullmatch(r".*REAL.*|.*FLOA.*|.*DOUB*", _type):
        return affinity.REAL.value
    else:
        return affinity.NUMERIC.value


class column_descriptor(NamedTuple):
    affinity: str | None  # the affinity of the collumn
    notnull: bool  # the entry at index 1 determines weather the collumn should be allowed to be null
    # False -> collumn is allowed to be null
    # True -> collumn is forbiden from beeing null
    primarykey: bool  # weather the attribute is supposed to be part of the primary key
    # Fasle -> collumn is not part of the primary key
    # True -> collumn is allowed to be part of the primary key
    #


class reference_constraint(NamedTuple):
    # according to the following https://stackoverflow.com/questions/44424476/output-of-the-sqlites-foreign-key-list-pragma
    # id # UNUSED
    # seq # UNUSED
    table: str  # index : 0 in this datastrucutre the name of the table in the schema being referenced
    frm: str  # index : 1 in this datastructure a collumn in the child key
    to: str  # index : 2 in this datastructure the CORRESPONDING collumn of the parent key
    # see https://sqlite.org/foreignkeys.html for the defenition of collumn and parent key
    # on_update UNUSED for know
    # on_delete, UNUSED for know
    # match UNUSED for know


# recieves a cursor that is doing a transaction
# checks if a table with the tablename exists
# and if it hast the collumns and constraintss specified by the argument
def __check_table(
    conn: sqlite3.Cursor,
    tablename: str,
    collumns: dict[str, column_descriptor],
    unique_constraints: AbstractSet[
        AbstractSet[str]
    ] = set(),  # a "set" of unique constraints, each unique constraint is a "set" of collumns inside the collumn with name tablename
    references: AbstractSet[reference_constraint] = set(),
) -> list[Exception] | None:
    # the collumns describe the name, affinity and if the collumn is NOT NULL for each column
    # we allow the affinity to also be none in the case of references
    # TODO think if that is a valid choice
    errors: list[Exception] = []
    try:
        if not conn.execute(
            "SELECT * FROM sqlite_master WHERE type='table' AND name=?", (tablename,)
        ).fetchall():
            errors.append(
                Exception(
                    f"The Table: {tablename} does not seem to exist inside of this jlog"
                )
            )
            return errors

        # Verify Logs table columns using PRAGMA (reflects current state)
        # TODO SQL injection potential!!!!!!
        pragma_result = conn.execute(f"PRAGMA table_info({tablename})").fetchall()
        # pragma_result format: (cid, name, type, notnull, dflt_value, pk)

        if not pragma_result:
            errors.append(
                Exception(
                    f"Unable to read {tablename} table schema with a PRAGMA statement"
                )
            )
            return errors

        real_columns_info = {
            row[1]: {
                "type": row[2],
                "notnull": row[3],
                "dflt_value": row[4],
                "pk": row[5],
            }
            for row in pragma_result
        }
        for col_name in collumns:
            if col_name not in real_columns_info:
                estr = f"Could not find required column: {col_name} inside of the existing collumns: {real_columns_info} of the table {tablename}"
                errors.append(Exception(estr))
            properties = collumns[col_name]
            reqd_affinity = properties[0]
            if (
                reqd_affinity is not affinity.NOTIMPORTANT.value
                and reqd_affinity
                != type_to_affintiy(real_columns_info[col_name]["type"])
            ):
                errors.append(
                    Exception(
                        f"{tablename} table column '{col_name}' has wrong type. Expected: {reqd_affinity}, Got: {real_columns_info[col_name]['type']}"
                    )
                )
            notnull = properties[1]
            if notnull != real_columns_info[col_name]["notnull"]:
                errors.append(
                    Exception(
                        f"in the table {tablename} the collumn {col_name} is supposed to have notnull={notnull} but it was {real_columns_info[col_name]['notnull']}"
                    )
                )
            pk = properties[2]
            if pk != (real_columns_info[col_name]["pk"] >= 1):
                if pk:
                    errors.append(
                        Exception(
                            f"in the table {tablename} the column {col_name} is supposed to be part of the primry key"
                        )
                    )
                else:
                    errors.append(
                        Exception(
                            f"in the table {tablename} the column {col_name} is supposed to not be part of the primary key"
                        )
                    )

        # TODO we dont terminate on errors directly but we need to decide when to stop and return the errors
        # Check commit_order has UNIQUE constraint
        # PRAGMA index_list shows all indexes on the table
        # TODO SQL injeciton potential
        index_list = conn.execute(f"PRAGMA index_list({tablename})").fetchall()
        # index_list format: (seq, name, unique, origin, partial)
        #
        #
        present_indexes = set()
        Labels_has_correc_unique_constraint = False
        for index in index_list:
            if str(index[2]) == "1":  # if the index is unique
                # get more information about that index
                index_name = index[1]
                index_info = conn.execute(
                    f"PRAGMA index_info('{index_name}')"
                ).fetchall()
                # index_info format: rank of the collumn indise the index, rank of the collumn inside of the the table, name of the colllum (null if rowid or expression)
                # Check if it's a single-column index on commit_order
                idx_col_nms = set(ent[2] for ent in index_info)
                for unique_col_ls in unique_constraints:
                    if set(unique_col_ls) == idx_col_nms:
                        # TODO i think this should not break even if there are multiple indexes for the same set of collumn names but i am not sure
                        present_indexes.add(unique_col_ls)

        assert present_indexes <= unique_constraints
        if present_indexes != unique_constraints:
            missing = unique_constraints - present_indexes
            for ent in missing:
                errors.append(
                    Exception(
                        f"for table{tablename} could not find a unique_constraint for the following columns {ent} inside of the indexes: {index_list}"
                    )
                )
        # TODO SQL injection potential
        reference_list = conn.execute(
            f"PRAGMA foreign_key_list({tablename})"
        ).fetchall()
        # refernence list struture according to https://stackoverflow.com/questions/44424476/output-of-the-sqlites-foreign-key-list-pragma
        # _, _, table, child_key, parent_key, _, _, _
        present_refernces = set()
        for ref in reference_list:
            for needed_ref in references:
                table_match = needed_ref[0] == ref[2]
                child_key_match = needed_ref[1] == ref[3]
                parent_key_match = False
                needed_parent_key = needed_ref[2]
                if needed_parent_key == "":
                    # TODO we dont allow the caller to leave this field empty, having the field equal "" is not specific
                    continue
                normalized_rowid_name = "rowid"
                if re.fullmatch(r"rowid|_rowid_|oid", needed_parent_key, re.IGNORECASE):
                    needed_parent_key = normalized_rowid_name
                actual_parent_key = ref[4]
                if actual_parent_key == "" or actual_parent_key == None:
                    # if i unserstand correctly, in this case, the collumn of the other table has not explicitly been mentioned in the defenition (a REFERENCES othertable) but if i am not mistaken this is jsut a shorthand for the primary key
                    # could not find detailed documentation for this except a phew sentences in https://sqlite.org/foreignkeys.html
                    # "Attaching a "REFERENCES <parent-table>" clause to a column definition creates a foreign key constraint that maps the column to the primary key of <parent-table>"
                    # https://sqlite.org/foreignkeys.html

                    parent_columns = conn.execute(f"PRAGMA table_info({ref[2]})")
                    """parent_columns_info = {
                        row[1]: {
                            "type": row[2],
                            "notnull": row[3],
                            "dflt_value": row[4],
                            "pk": row[5],
                        }
                        for row in parent_columns
                     }"""
                    pkcount = 0
                    refd_col_nm = ""
                    for row in parent_columns:
                        assert isinstance(row[5], int)
                        ispk = row[5]
                        if ispk:
                            pkcount += 1
                            assert isinstance(row[1], str)
                            refd_col_nm = row[1]

                    if pkcount == 0:
                        # TODO parhaps we should check first if this is a without rowid table
                        actual_parent_key = normalized_rowid_name
                    elif pkcount > 1:
                        errors.append(
                            Exception(
                                f"error while checking references of table {tablename}: there seems to be a SINGLE collumn seems to reference multiple primary key collumns in another table {ref[2]}"
                            )
                        )
                    else:
                        actual_parent_key = refd_col_nm

                if re.fullmatch(r"rowid|_rowid_|oid", actual_parent_key, re.IGNORECASE):
                    actual_parent_key = normalized_rowid_name

                parent_key_match = needed_parent_key == actual_parent_key
                if table_match and child_key_match and parent_key_match:
                    present_refernces.add(needed_ref)

        assert present_refernces <= references
        if present_refernces != references:
            for ref in references - present_refernces:
                errors.append(
                    Exception(
                        f"error while checking table: {tablename}. there seems to be no reference for: {ref}"
                    )
                )
        if len(errors) != 0:
            return errors
        return None
    except Exception as e:
        return [
            Exception(
                f"a exception: {eu.e2str(e)}, occured while checking the table {tablename}"
            )
        ] + (errors)


# recieves a transaction/Cursor

# does not change the state of the database

# returns
# None if it is a valid file in the newest version
# a Exception if it not a valid jlog file
# string with the jlog file if it is a VALID jlog file in the older version


def __check_valid_jlog_file_version_2_1(conn: sqlite3.Cursor) -> Exception | None:
    """
    Validates if a SQLite database conforms to JLOG file format version 2.1.

    Args:
        conn: An already opened sqlite3.Cursor object

    Returns:
        None if valid, Exception describing the validation error otherwise
    """
    try:
        # Check if INFO table exists
        result = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='INFO'"
        ).fetchone()

        if not result:
            return Exception("Missing required table: INFO")

        # Verify INFO table was created with exact SQL
        expected_info_sql = "CREATE TABLE INFO(key TEXT PRIMARY KEY, value TEXT)"
        actual_sql = result[0]
        if actual_sql != expected_info_sql:
            return Exception(
                f"INFO table schema mismatch. Expected: '{expected_info_sql}', Got: '{actual_sql}'"
            )

        # Check required INFO entries
        required_info = {
            "filetype": "jlog file",
            "version": JLOG2_1_VERSIONSTR,
            "description": "a file to write down text",
        }

        for key, expected_value in required_info.items():
            result = conn.execute(
                "SELECT value FROM INFO WHERE key = ?", (key,)
            ).fetchone()[0]

            if not result:
                return Exception(f"Missing required INFO entry: key='{key}'")

            if result != expected_value:
                return Exception(
                    f"Invalid INFO entry for key='{key}'. Expected: '{expected_value}', Got: '{result}'"
                )

        # Checking the Logs table
        """
    The Logs table should have at least the collumns and constrains as a table created by the following query: 
        "CREATE TABLE Logs(text TEXT, time_started TEXT, duration_sec FLOAT, commit_order INTEGER UNIQUE NOT NULL);"
    
    The necessary collumn_names and constraints listed out are:
        - a collumn named text with the affinity type TEXT
        - a collumn time_started with affinity type of TEXT
        - a collumn duration_sec with the affinity type REAL
        - a collumn commit_order with the affinity type INTEGER 
            - with the NOT NULL
            - and a UNIQUE INDEX
        """
        # we also implement the check with another helper function i developed
        res = __check_table(
            conn,
            "Logs",
            {
                "text": column_descriptor(affinity.TEXT.value, False, False),
                "time_started": column_descriptor(affinity.TEXT.value, False, False),
                "duration_sec": column_descriptor(affinity.REAL.value, False, False),
                "commit_order": column_descriptor(affinity.INTEGER.value, True, False),
            },
            set([frozenset(["commit_order"])]),
        )
        if res != None:
            return Exception(
                f"the Logs table did not pass the check, here is the response: {res}"
            )
        # Check if Logs table exists
        result = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='Logs'"
        ).fetchone()[0]

        if not result:
            return Exception("Missing required table: Logs")

        # Verify Logs table columns using PRAGMA (reflects current state)
        pragma_result = conn.execute("PRAGMA table_info(Logs)").fetchall()
        # pragma_result format: (cid, name, type, notnull, dflt_value, pk)

        if not pragma_result:
            return Exception("Unable to read Logs table schema")

        labeling_column_info = {
            row[1]: {
                "type": row[2],
                "notnull": row[3],
                "dflt_value": row[4],
                "pk": row[5],
            }
            for row in pragma_result
        }

        # Check required columns with correct types
        expected_columns = {
            "text": "TEXT",
            "time_started": "TEXT",
            "duration_sec": "REAL",
            "commit_order": "INTEGER",  # we check for not null later
        }

        for col_name, expected_type in expected_columns.items():
            if col_name not in labeling_column_info:
                estr = f"Could not find required column: {col_name} inside of the existing collumns: {labeling_column_info}"
                return Exception(estr)

            actual_type = labeling_column_info[col_name]["type"]
            # SQLite affinity: REAL can be stored as FLOAT
            if expected_type == "REAL" and actual_type in ["REAL", "FLOAT"]:
                continue
            if actual_type != expected_type:
                return Exception(
                    f"Logs table column '{col_name}' has wrong type. Expected: {expected_type}, Got: {actual_type}"
                )

        # Check commit_order has NOT NULL constraint
        if labeling_column_info["commit_order"]["notnull"] != 1:
            return Exception(
                f"Logs table commit_order column missing NOT NULL constraint: {labeling_column_info}"
            )

        # Check commit_order has UNIQUE constraint
        # PRAGMA index_list shows all indexes on the table
        index_list = conn.execute("PRAGMA index_list(Logs)").fetchall()
        # index_list format: (seq, name, unique, origin, partial)

        # see if there is a unique index for the commit_order column
        Labels_has_correc_unique_constraint = False
        for index in index_list:
            if str(index[2]) == "1":  # if the index is unique
                # get more information about that index
                index_name = index[1]
                index_info = conn.execute(
                    f"PRAGMA index_info('{index_name}')"
                ).fetchall()

                # Check if it's a single-column index on commit_order
                if len(index_info) == 1 and index_info[0][2] == "commit_order":
                    Labels_has_correc_unique_constraint = True
                    break

        if not Labels_has_correc_unique_constraint:
            return Exception(
                f"Logs table commit_order column missing UNIQUE constraint inside of the indexes: {index_list}"
            )

        # Logs table checks passed

        # all necessary tables exists and are correct

        # checking the Label extension if it is present
        """

#### LABEL EXTENSION
        - associtate logs with themes/abstracter ideas, which also makes it easyer to search for a specific log
        - Labels table, a table that stores labels that we use to label the logs 
            the Label table should be created with this query:
            "CREATE TABLE Labels(name TEXT, description TEXT, UNIQUE(name, description));"                          
        - labeling table, a table that serves as a relation betwenn Labels and Logs
            the labeling table should be created with this query:
            "CREATE TABLE labeling(Log NOT NULL  REFERENCESLogs, label NOT NULL REFERENCES Labels, UNIQUE(Log, label));"
        
        - sublables table, a table that categorizes labels into thurther sublabels
            "CREATE TABLE sublables(parent NOT NULL REFERENCES Labels, child NOT NULL REFERENCES Labels, UNIQUE(parent, child))
            - this relation forms a Directed acyclic graph structure 
        
        for all these table defenitions it is only required that the specified collumns exist, that their affinity needs to be as specified, and the specifieed constraintss need to exists"""

        if conn.execute(
            "SELECT * FROM sqlite_master WHERE type='table' AND name='Labels'"
        ).fetchone():
            needed_entries = {"name": "TEXT", "description": "TEXT"}
            # get the collumns of the Labels table
            labeling_collumns = conn.execute("PRAGMA table_info(Labels)").fetchall()
            # pragma_result format: (cid, name, type, notnull, dflt_value, pk)

            if not labeling_collumns:
                return Exception("Unable to read Logs table schema")

            labeling_column_info = {
                row[1]: {
                    "type": row[2],
                    "notnull": row[3],
                    "dflt_value": row[4],
                    "pk": row[5],
                }
                for row in labeling_collumns
            }

            for needed_collumn, needed_affinity in needed_entries.items():
                if needed_collumn not in labeling_column_info:
                    return Exception(
                        f"the collumn: {needed_collumn} was not present in the Labels Table"
                    )
                if needed_affinity != labeling_column_info[needed_collumn]["type"]:
                    return Exception(
                        f"the collumn: {needed_collumn} was of type: {labeling_column_info[needed_collumn]['type']} instead of type: {needed_collumn}"
                    )

            # check the unique constraint of the Labels table
            Labels_indexes = conn.execute("PRAGMA index_list(Labels)").fetchall()
            # index_list format: (seq, name, unique, origin, partial)

            # see if there is a unique index for the commit_order column
            Labels_has_correc_unique_constraint = False
            for index in Labels_indexes:
                if str(index[2]) == "1":  # if the index is unique
                    # get more information about that index
                    index_name = index[1]
                    index_info = conn.execute(
                        f"PRAGMA index_info('{index_name}')"
                    ).fetchall()

                    # Check if it's a single-column index on commit_order
                    if len(index_info) == 2:
                        if not (
                            index_info[0][2] == "name" or index_info[1][2] == "name"
                        ):
                            continue
                        if not (
                            index_info[0][2] == "description"
                            or index_info[1][2] == "description"
                        ):
                            continue
                        Labels_has_correc_unique_constraint = True
                        break

            if not Labels_has_correc_unique_constraint:
                return Exception(
                    f"Logs table commit_order column missing UNIQUE constraint inside of the indexes: {index_list}"
                )

        """
        - labeling table, a table that serves as a relation betwenn Labels and Logs
            the labeling table should be created with this query:
            "CREATE TABLE labeling(Log NOT NULL  REFERENCES Logs, label NOT NULL REFERENCES Labels, UNIQUE(Log, label));"
        """
        if conn.execute(
            "SELECT * FROM sqlite_master WHERE type='table' AND name=?",
            (J2_1_LABELING,),
        ).fetchone():
            needed_entries = {"Log": "", "label": ""}
            # get the collumns of the Labels table
            labeling_collumns = conn.execute(
                # TODO SQL INJECTION POTENTIAL
                f"PRAGMA table_info({J2_1_LABELING})"
            ).fetchall()
            # pragma_result format: (cid, name, type, notnull, dflt_value, pk)

            if not labeling_collumns:
                return Exception(
                    f"Errror: could not find any collumns in the {J2_1_LABELING} table"
                )

            labeling_column_info = {
                row[1]: {
                    "type": row[2],
                    "notnull": row[3],
                    "dflt_value": row[4],
                    "pk": row[5],
                }
                for row in labeling_collumns
            }

            for needed_collumn, _ in needed_entries.items():
                if needed_collumn not in labeling_column_info:
                    return Exception(
                        f"the collumn: {needed_collumn} was not present in the labeling Table"
                    )
                if labeling_column_info[needed_collumn]["notnull"] != 1:
                    return Exception(
                        f"the collumns:: {needed_collumn} does not seem to be null"
                    )

            # check the unique constraint of the Labels table
            Labels_indexes = conn.execute("PRAGMA index_list(Labels)").fetchall()
            # index_list format: (seq, name, unique, origin, partial)

            # see if there is a unique index for the commit_order column
            Labels_has_correc_unique_constraint = False
            for index in Labels_indexes:
                if str(index[2]) == "1":  # if the index is unique
                    # get more information about that index
                    index_name = index[1]
                    index_info = conn.execute(
                        f"PRAGMA index_info('{index_name}')"
                    ).fetchall()

                    # Check if it's a single-column index on commit_order
                    if len(index_info) == 2:
                        if not (
                            index_info[0][2] == "name" or index_info[1][2] == "name"
                        ):
                            continue
                        if not (
                            index_info[0][2] == "description"
                            or index_info[1][2] == "description"
                        ):
                            continue
                        Labels_has_correc_unique_constraint = True
                        break

            if not Labels_has_correc_unique_constraint:
                return Exception(
                    f"Logs table commit_order column missing UNIQUE constraint inside of the indexes: {index_list}"
                )
            res = __check_table(
                conn,
                "labeling",
                {
                    "Log": column_descriptor(affinity.NOTIMPORTANT.value, True, False),
                    "label": column_descriptor(
                        affinity.NOTIMPORTANT.value, True, False
                    ),
                },
                set([frozenset(["Log", "label"])]),
                set(
                    [
                        reference_constraint("Logs", "Log", "rowid"),
                        reference_constraint("Labels", "label", "rowid"),
                    ]
                ),
            )
            if res != None:
                return Exception(
                    f"checking the labeling table failed, here is more info: {res}"
                )

        # TODO SQL injection potential
        if conn.execute(
            f"SELECT * FROM sqlite_master WHERE type='table' AND name='{J2_1_SUBLABELS}';"
        ).fetchone():
            res = __check_table(
                conn,
                J2_1_SUBLABELS,
                {
                    "parent": column_descriptor(
                        affinity.NOTIMPORTANT.value, True, False
                    ),
                    "child": column_descriptor(
                        affinity.NOTIMPORTANT.value, True, False
                    ),
                },
                set([frozenset(["parent", "child"])]),
                set(
                    [
                        reference_constraint("Labels", "parent", "rowid"),
                        reference_constraint("Labels", "child", "rowid"),
                    ]
                ),
            )
            if res != None:
                return Exception(
                    f"checking if the sublabels tbale is correct failed, here is more info: {res}"
                )
        if conn.execute(
            "SELECT * FROM sqlite_master WHERE type='table' AND name = '{J2_1_REFERECES_TBL_NM}'"
        ).fetchone():
            res = __check_table(
                conn,
                "references",
                {
                    "refed": column_descriptor(
                        affinity.NOTIMPORTANT.value, True, False
                    ),
                    "referer": column_descriptor(
                        affinity.NOTIMPORTANT.value, True, False
                    ),
                },
                set([frozenset(["refed", "referer"])]),
                set(
                    [
                        reference_constraint("Logs", "refed", "rowid"),
                        reference_constraint("Logs", "referer", "rowid"),
                    ]
                ),
            )

            if res != None:
                return Exception(
                    f"a error occured while checking hte table references, here is more info: {res}"
                )
        return None

    except sqlite3.Error as e:
        return Exception(
            f"SQLite error during validation: {traceback.format_exception(e)}"
        )
    except Exception as e:
        return Exception(
            f"Unexpected error during validation: {traceback.format_exc(e)}"
        )


# TODO defie what exactly is meant by lossless
# TODO a lossless conversion is one that can be undone
# if i convert file A int a file B, into a new format
# then if B does not get modified it needs to be possible to convert B backt to A exactly
# TODO what do we mean by exactly
# do all bits have to be the same??
# doe we insteaad focus on if every entryy in the original A also exists in this new A
# TODO for this we can use sqlite  diff perhaps?
# is it alway possible to losslessly convert between two file formats?
# i dont think so
# HERE IS A SIMPLE THEORETICAL EXAMPLE:
# picture a file in format A
# picture a file format B where the format dictates that the file cant be longer than 1000 characters

# TODO what does conversion even mean?
# say i convert a jlog file in versio 2.0 into a jlog file of versoin 2.1 by just creating storing the binary values of the entire original file into one single log of the version 2.1 file
# todo this is technically a lossless conversion but it does not feel like a "sane" conversion

# TODO if something is converted properly the same things should be stored in the same place
# both the files in version 2.0 and 2.1 store Logs
# a sane conversion from v2.0 to version v2.1 would make it so that the logs that where stored in version v2.0 are avalible in the table where v2.1 would expect them

# TODO another definition for lossless conversion from A to B ist that all information in A can be found in B
# TODO the question becomes what even is all information in A


# TODO if a file cant be losslessly converted into a new format how do we convey the information that has is going to get lost to the user

# TODO what do we want? what are we even talking about?

# upgrading a file is scary if it is not a test file
# the file you are upgrading already contains information
# and you want that information to still be there in the new version
# you dont want to loose anything
# and the problem is that programms make mistakes

# TODO isnt the obvious answer to keep a copy of the original and upgrade the file?
# what about if there is a error in the upgraded file and it has to be fixed


def update_v2_0_to_v2_1_lossles(
    file: fm.lock_grant,
) -> Exception | None:  # TODO type hinting
    # TODO check that the file is in a absoluteley CORRECT FILE FORMAT, no checks should be skipped
    try:
        with sqlite3.connect(file.abspath) as conn:
            try:
                # TODO the logic of this program relies on the "assumption" that if the "OR ROLLBACK" clause or similar clauses cause the execute and executescript methods to raise a exception!!!

                conn.execute("BEGIN TRANSACTION EXCLUSIVE")
                err = check_valid_jlog_file_v2_0(conn.cursor())
                if err != None:
                    log(
                        0,
                        f"ERROR while updating jlog file from verion 2.0 to 2.1: {err}",
                    )
                    conn.execute("ROLLBACK;")
                    conn.rollback()
                    return Exception(
                        f"ERROR while updating jlog file from verion 2.0 to 2.1: {err}"
                    )
                log(0, "starting to update the file")
                update_start_datetime_str: str = _time_UTC_jlog2_1_format()
                # rename the "date_created" attribute to "time_created"
                rows_time_created_old_format = conn.execute(
                    "SELECT value FROM INFO WHERE key = ?",
                    (J2_0_INFO_DATETIME_CREATED,),
                ).fetchall()
                # f the date_createad exists update it
                if len(rows_time_created_old_format) == 1:
                    time_created_old_format = rows_time_created_old_format[0][0]
                    # TODO ensure that this key is NOT inside of the version2.0 file
                    tm = __jlog2_0_format_time_UTC(time_created_old_format)
                    time_created_new_format = _time_UTC_jlog2_1_format(tm)
                    _tm = _jlog2_1_format_time_UTC(time_created_new_format)
                    if tm != _tm:
                        raise Exception(
                            f"TIME FORMAT ISSUE: {time_created_old_format} != {time_created_new_format}"
                        )
                    conn.execute(
                        "INSERT OR ROLLBACK INTO INFO(key, value) VALUES(?, ?)",
                        (J2_1_INFO_TIME_CREATED_KEY, time_created_new_format),
                    )
                    conn.execute(
                        "DELETE FROM INFO WHERE key = ?", (J2_0_INFO_DATETIME_CREATED,)
                    )
                # update Log table
                # commit_order now has a unique constraint
                old_commit_order_name = (
                    "old_commit_order_deprectaded_since_update_to_version_2_1"
                )
                old_time_started_name = (
                    "old_time_started_deprectaded_since_update_to_version_2_1"
                )
                conn.executescript(
                    # TODO SQL INJECTION POTENTIAL
                    f"ALTER TABLE Logs RENAME COLUMN {J2_0_LOGS_COMMIT_ORDER} TO {old_commit_order_name};"
                    f"ALTER TABLE Logs RENAME COLUMN {J2_0_LOGS_TIME_STARTED} TO {old_time_started_name};"
                    f"ALTER TABLE Logs ADD COLUMN {J2_1_LOGS_COMMIT_ORDER} INTEGER NOT NULL DEFAULT (67);"
                    # we add the unique constraint later
                    f"ALTER TABLE Logs ADD COLUMN {J2_1_LOGS_TIME_STARTED} TEXT"
                )
                # new format for the time:
                # TODO make it so that the sql fails if a string cant be converted to the new format
                conn.execute(
                    # TODO SQLINJECTION POTENTIAL
                    ""
                    f"UPDATE OR ROLLBACK Logs SET {J2_1_LOGS_COMMIT_ORDER} = {old_commit_order_name}, {J2_1_LOGS_TIME_STARTED} = strftime('{_time_UTC_jlog2_1_scheme}', substr({old_time_started_name}, 16, 4) || '-' || substr({old_time_started_name}, 13,2) || '-' || substr({old_time_started_name}, 10,2) || 'T' || substr({old_time_started_name}, 7, 2) || ':' || substr({old_time_started_name}, 4, 2) ||':'|| substr({old_time_started_name}, 1, 2))"
                )
                # TODO SQL INJECTION POTENTIAL
                badrows = conn.execute(
                    f"SELECT * FROM {J2_0_LOGS} WHERE ({J2_0_LOGS_TIME_STARTED} ISNULL AND {old_time_started_name} IS NOT NULL) OR ({J2_0_LOGS_TIME_STARTED} IS NOT NULL AND {old_time_started_name} ISNULL)"
                ).fetchall()
                if len(badrows) > 0:
                    conn.execute(f"ROLLBACK")
                    conn.rollback()
                    return Exception(
                        f"some rows dates could not be converted correctly {badrows[1]}"
                    )
                # now we add the unique constraint to the commit_order
                conn.execute(
                    "CREATE UNIQUE INDEX idx_commit_order ON Logs(commit_order);"
                )
                # update Labels and labeling table if they exist?
                old_labels_name = "old_Labels_deprectaded_since_update_to_version_2_1"
                conn.executescript(
                    ""
                    f"ALTER TABLE Labels RENAME TO {old_labels_name};"
                    "CREATE TABLE Labels(name TEXT, description TEXT, UNIQUE(name, description));"
                    f"INSERT OR ROLLBACK INTO Labels SELECT * FROM {old_labels_name};"
                )
                # update the labeling and Lables table

                # Labels table
                # TODO SQLINJECTION POTENTIAL
                labels_unique_index_nm = f"{J2_0_LABELS}_unique_idx"
                conn.execute(
                    f"CREATE UNIQUE INDEX IF NOT EXISTS {labels_unique_index_nm} ON {J2_0_LABELS}({J2_0_LABELS_NAME},{J2_0_LABELS_DESCRIPTION})"
                )

                # labeling table
                # TODO SQLINJECTION POTENTIAL
                deprecated_labeling = f"{J2_0_LABELING}_deprecated_since_update_to_2_1"
                conn.execute(
                    f"ALTER TABLE {J2_0_LABELING} RENAME TO {deprecated_labeling}"
                )
                conn.execute(
                    f"CREATE TABLE {J2_1_LABELING}({J2_1_LABELING_LOG} NOT NULL REFERENCES Logs, {J2_1_LABELING_LABEL} NOT NULL REFERENCES Labels, UNIQUE({J2_1_LABELING_LOG}, {J2_1_LABELING_LABEL}));"
                )
                conn.execute(
                    f"INSERT INTO {J2_1_LABELING} (rowid, {J2_1_LABELING_LOG}, {J2_0_LABELING_LABEL}) SELECT rowid, {J2_1_LABELING_LOG}, {J2_0_LABELING_LABEL} FROM {deprecated_labeling}"
                )
                conn.execute(
                    "UPDATE INFO SET value = ? WHERE key = ?",
                    (
                        NEWEST_JLOG_VERSION,
                        INFO_TABLE_VERSION_KEY,
                    ),
                )
                # TODO should this be the datetime that the update started or the datetime that the update was finished
                conn.execute(
                    "INSERT INTO INFO(key, value) VALUES (?,?), (?,?);",
                    (
                        J2_1_INFO_TIME_UPDATED_TO_2_1_VERSION_KEY,
                        update_start_datetime_str,
                        J2_1_INFO_PREV_VERSION_TO_2_1_UPDATE_KEY,
                        JLOG2_0_VERSIONSTR,
                    ),
                )
                err = __check_valid_jlog_file_version_2_1(conn.cursor())
                if err != None:
                    log(
                        0,
                        f"ERROR while updating jlog file from version 2_0 to version 2_1 while checking if it is a valid file in version 2.1: {err}",
                    )
                    conn.execute("ROLLBACK;")
                    conn.rollback()
                    return Exception(
                        f"ERROR while updating jlog file from version 2_0 to version 2_1: {traceback.format_exception(err)}"
                    )
                conn.execute("COMMIT TRANSACTION;")
                # changes should already have been commited but we can do it again to be sure since commit does not throw an exception
                conn.commit()
                return None
            except Exception as e:
                conn.execute("ROLLBACK")
                conn.rollback()
                log(
                    0,
                    f"ERROR WHILE UPDATING FILE FROM VERSION 2.0 to version 2.1: {traceback.format_exc(e)}",
                )
                return e
    except Exception as e:
        return e


# returns None if the file is not in one of the versions between v0 untill the newest version of jlog version 2
def determine_version_v0_till_newest(
    f: fm.lock_grant,
) -> str | None:  # TODO do type hinting for this function
    with sqlite3.connect(f.abspath) as conn:
        # TODO verify that this is actually checking if the connection opend successfully
        # TODO perhaps we should check first if the INFO table exists and is in the right scheme
        try:
            versionentrys = conn.execute(
                "SELECT * FROM INFO WHERE key = ?;", (INFO_TABLE_VERSION_KEY,)
            ).fetchall()
        except Exception as e:
            log(
                0,
                f"there was a error while trying to read the version from the INFO table: {e}",
            )
            # TODO same isse here does the connection get closed properly
            return None
        if len(versionentrys) != 1:
            log(
                0,
                f"the ammount of entrys retrieved by the query that is supposed to read the version number was not 1 but was {len(versionentrys)}",
            )
            return None
        versionentrys = versionentrys[0]
        assert versionentrys[0] == INFO_TABLE_VERSION_KEY
        return versionentrys[1]


def determine_version(file: fm.lock_grant) -> str | None:
    version = determine_version_v0_till_newest(file)
    return version


# initializes a empty sqlite3 file into the newest version
def __init_empty_sqlite_jlog_file(f: sqlite3.Connection) -> Exception | None:
    try:
        cur_time = time.gmtime()
        entries = f.execute("SELECT * FROM sqlite_master").fetchall()
        if len(entries) > 0:
            errstr = "ERROR in init empty jlog file jlog file is not actually empty"
            log(0, errstr)
            return Exception(errstr)
        f.executescript(f"""
            CREATE TABLE INFO(key TEXT PRIMARY KEY, value TEXT);
            INSERT INTO INFO (key, value) VALUES 
                ("filetype", "jlog file"),
                ("version", '{NEWEST_JLOG_VERSION}'), 
                ("description", '{NEWEST_JLOG_DESCRIPTION}');
            CREATE TABLE Logs(text TEXT, time_started TEXT, duration_sec FLOAT, commit_order INTEGER UNIQUE NOT NULL);
            """)
        # TODO instead of using a key named date_created the version 2.1 uses a key datetime_created
        conn = f.execute(
            f"INSERT INTO INFO (key, value) VALUES ({J2_1_INFO_TIME_CREATED_KEY}, ?)",
            (_time_UTC_jlog2_1_format(cur_time),),
        )
        err = check_valid_jlog_file_newest_version(conn)
        if err != None:
            log(
                0,
                "UNEXCPECTED ERROR: tried to initialize a jlog file but after initialization the check if the file is correct did not pass :(",
            )
            f.rollback()
            log(
                0,
                f"the file that you have to delete is called: {f} and has to be removed manually because this appliation does not remove files automatically",
            )
            return err
        assert err == None
        f.commit()
        return err
    except Exception as e:
        log(0, "Exception occured in init_empty_jlog_file: " + str(e))
        log(
            0,
            f"the file that you have to delete is called: {f} and has to be removed manually because this appliation does not remove files automatically",
        )
        return e


# creates a jlog file in the newest version at the specified path
def create_file(path) -> Exception | None:
    # TODO is grant_lock_file already ensuring that the path is relative?
    try:
        g, err = fm.grant_lock_file(path)
        if not isinstance(g, fm.lock_grant):
            return
        with g:
            f = sqlite3.connect(path)
            tables = f.execute("SELECT * FROM sqlite_master").fetchall()
            if tables:
                log(0, "cant create file because the file is not empty")
                for table in tables:
                    log(1, str(table))
                return None
            err = __init_empty_sqlite_jlog_file(f)
            if err != None:
                log(0, "something went wrong in init_empty_jlog_file in create_file")
                return Exception(err)
            f.close()
            return None
    except Exception as e:
        log(0, e)
        return e


class LogEntry:
    def __init__(
        self,
        text: str | None,
        time_started: str | None,
        duration_sec: float,
        commit_order: int,
        row_ID: int,
    ):
        self.text: str | None = text
        self.time_started: str | None = time_started
        self.duration_sec: float = duration_sec
        self.commit_order: int = commit_order
        self.row_ID: int = row_ID

    def __str__(self):
        return f"Jlog 2.0 Log entry: text: {self.text} time_started: {self.time_started} duration: {self.duration_sec} commit_order: {self.commit_order} rowID: {self.row_ID}\n"

    def json(self):
        print(self)
        print("hakuna")
        print(
            {
                self.text,
                self.time_started,
                self.duration_sec,
                self.commit_order,
                self.row_ID,
            }
        )
        return json.dumps(
            {
                "text": self.text,
                "datetime_started": self.time_started,
                "duration_sec": self.duration_sec,
                "commit_order": self.commit_order,
                "row_ID": self.row_ID,
            }
        )


class Label:
    def __init__(self, name, description, rowID):
        self.name = name
        self.description = description
        self.row_ID = rowID

    def __str__(self):
        return f"Jlog 2.0 Label entry: text: {self.name} description: {self.description} rowID: {self.row_ID}"


def fetch_exactly_one(cur: sqlite3.Cursor):
    all = cur.fetchall()
    if len(all) == 0:
        raise Exception("0 rows fetched from query")
    if len(all) > 1:
        raise Exception("more than 1 row returned from fetch: " + str(all))
    return all[0]


class IntRange:
    # the value None indicates that that specifc range has No min/mix
    def __init__(self, min: int | None, max: int | None):
        if (type(min) not in [type(None), int]) or (type(max) not in [type(None), int]):
            raise TypeError("error in intrange: types are not correct ")
        self.max = max
        self.min = min


class FloatRange:
    def __init__(self, min: float, max: float):
        if type(min) not in [type(None), float] or type(max) not in [type(None), float]:
            raise TypeError("error in floatrange: types are not correct ")
        self.max = max
        self.min = min


class DateTimeRange:
    def __init__(self, min: time.struct_time, max: time.struct_time):
        if type(min) not in [type(None), time.struct_time] or type(max) not in [
            type(None),
            time.struct_time,
        ]:
            raise TypeError("error in daterange: types are not correct ")
        self.max = max
        self.min = min


class JLogFile:
    def __init__(self, g: fm.open_grant):
        with sqlite3.connect(g.abspath) as f:
            conn = f.execute("BEGIN TRANSACTION;")
            err = check_valid_jlog_file_newest_version(conn)
            if err != None:
                f.rollback()
                log(
                    0,
                    f"file on {g.abspath} is not a valid jlog 2 file VERSION: {NEWEST_JLOG_VERSION} because: {err}",
                )
                raise err
            f.rollback()
            self.f = f
            return
        raise Exception("could not open file/wasnt allowed to open file")

    def close(s):
        s.f.close()

    def insert_log(
        self, text: str, time_started_t: time.struct_time, duration: float
    ) -> LogEntry | Literal[False]:
        try:
            # TODO perhaps we should assert that the string is actually an aski string
            assert duration > 0
            time_started = _time_UTC_jlog2_1_format(time_started_t)
            logentry = self.f.execute(
                """
            INSERT INTO Logs(text, time_started, duration_sec, commit_order) 
            VALUES (?,?,?, (CASE WHEN (SELECT max(commit_order) FROM Logs) IS NULL THEN 0 ELSE (SELECT max(commit_order) + 1 FROM Logs) END))
            RETURNING text, time_started, duration_sec, commit_order, rowID""",
                (text, time_started, duration),
            ).fetchall()
            if len(logentry) == 0:
                log(0, "failed to insert log")
                self.f.rollback()
                return False
            if len(logentry) > 1:
                log(0, "ERROR, excpected only one log to be inserted\n")
                self.f.rollback()
                return False
            logentry = logentry[0]
            self.f.commit()
            return LogEntry(
                logentry[0], logentry[1], logentry[2], logentry[3], logentry[4]
            )
        except Exception as e:
            log(
                0,
                "An Error occured while trying to insert a log: "
                + str(traceback.format_exception(e)),
            )
            return False

    # TODO do a method definition
    # in commit order we also implemented logic for when you want to ONLY hve a min or a max
    def get_logs_by(
        s,
        text: str | None | Literal[False] = False,
        time_started: DateTimeRange | None | Literal[False] = False,
        duration: FloatRange | None | Literal[False] = False,
        commit_order: IntRange | Literal[False] = False,
        limit: int | None = None,
        ascending: bool = True,  # true if you want ascending order, false if you want descending order
    ) -> list[LogEntry]:

        where_clauses = []
        params = []

        # Handle text filter
        if text is not False:
            if text is None:
                where_clauses.append("text IS NULL")
            else:
                where_clauses.append("text = ?")
                params.append(text)

        # Handle time_started filter
        if time_started is not False:
            if time_started is None:
                where_clauses.append("time_started IS NULL")
            else:
                # Convert struct_time to ISO 8601 format for comparison
                if time_started.min is not None:
                    min_time = time.strftime("%Y-%m-%dT%H:%M:%SZ", time_started.min)
                    where_clauses.append("time_started >= ?")
                    params.append(min_time)
                if time_started is not None:
                    max_time = time.strftime("%Y-%m-%dT%H:%M:%SZ", time_started.max)
                    where_clauses.append("time_started <= ?")
                    params.append(max_time)

        # Handle duration filter
        if duration is not False:
            if duration is None:
                where_clauses.append("duration_sec IS NULL")
            else:
                if duration.min is not None:
                    where_clauses.append("duration_sec >= ?")
                    params.append(duration.min)
                if duration.max is not None:
                    where_clauses.append("duration_sec <= ?")
                    params.append(duration.min)

        # Handle commit_order filter
        if commit_order is not False:
            # commit_order is NOT NULL, so no None check needed
            if commit_order.min is not None:
                where_clauses.append("commit_order >= ?")
                params.append(commit_order.min)
            if commit_order.max is not None:
                where_clauses.append("commit_order <= ?")
                params.append(commit_order.max)

        # Build the WHERE clause
        if where_clauses:
            where_sql = " AND ".join(where_clauses)
        else:
            # No filters specified, return all logs
            where_sql = "1=1"

        orderclause = ""
        if ascending:
            orderclause = "ORDER BY commit_order ASC"
        else:
            orderclause = "ORDER BY commit_order DESC"

        limitclause = ""
        if limit is not None:
            limitclause = "LIMIT ?"
            params.append(limit)

        logs = s.f.execute(
            f"SELECT text, time_started, duration_sec, commit_order, rowID FROM Logs WHERE {where_sql} {orderclause} {limitclause}",
            tuple(params),
        ).fetchall()

        ret = []
        for l in logs:
            ret.append(LogEntry(l[0], l[1], l[2], l[3], l[4]))
        return ret

    def create_label(self, name, description) -> Label | Literal[False]:
        try:
            labelentry = (
                self.f.execute("""
            CREATE TABLE Labels IF NOT EXISTS;""")
                .execute(
                    """
            INSERT INTO Labels(name, description) VALUES(?,?) RETURNING rowID,name,description;""",
                    (name, description),
                )
                .fetchall()
            )
            if len(labelentry) == 0:
                log(0, "ERROR failed to create label")
                self.f.rollback()
                return False
            if len(labelentry) > 1:
                log(0, "UNEXPECTED ERROR: created more then one label... Rolling back")
                self.f.rollback()
                return False
            labelentry = labelentry[0]
            self.f.commit()
            return Label(labelentry[1], labelentry[2], labelentry[0])
        except Exception as e:
            log(0, "AN ERROR occured while creating label " + str(e))
            return False

    def get_label_by(
        self,
        name: str | Literal[False] = False,
        description: str | Literal[False] = False,
    ) -> Label | Literal[False]:
        try:
            label = fetch_exactly_one(
                self.f.executescript("CREATE TABLE Lables IF NOT EXISTS;").execute(
                    "SELECT name, description, rowID FROM Labels WHERE (name = ? OR ?) AND (description = ? OR ?) AND (rowID = ? OR ?)",
                    (
                        str(name),
                        name == False,
                        str(description),
                        description == False,
                    ),
                )
            )
            return Label(label[0], label[1], label[2])
        except Exception as e:
            log(0, "AN ERROROCCURED while gettting a label in get_label_by: " + str(e))
            return False

    def label_log(self, log: LogEntry, label: Label) -> bool:
        if log == None or label == None:
            applog.log(0, "the provided log or label are None... cant label")
            return False
        try:
            labelingentry = (
                self.f.executescript("""
            CREATE TABLE labeling IF NOT EXISTS;
            """)
                .execute(
                    """
            WITH log as (SELECT rowID FROM Logs l WHERE 
                l.text = ? AND 
                l.duration_sec = ? AND 
                l.time_started = ? AND 
                l.commit_order = ? AND 
                l.rowID = ?),
            label as (SELECT rowID FROM Labels g WHERE 
                g.name = ? AND
                g.description = ? AND
                g.rowID = ?)
            INSERT INTO labeling (Log, label) SELECT log.rowID as Log, label.rowID as label FROM log, label RETURNING Log, label, rowID""",
                    (
                        log.text,
                        log.duration_sec,
                        log.time_started,
                        log.commit_order,
                        log.row_ID,
                        label.name,
                        label.description,
                        label.row_ID,
                    ),
                )
                .fetchall()
            )
            if len(labelingentry) == 0:
                applog.log(
                    0,
                    "could not label the provided log with said label\nlog: "
                    + str(log)
                    + "\nlabel: "
                    + str(label),
                )
                self.f.rollback()
                return False
            if len(labelingentry) > 1:
                applog.log(
                    0,
                    "UNEXCPECTED ERROR more than one entry was labeld.... rolling back\n",
                )
                self.f.rollback()
                return False
            self.f.commit()
            return True
        except Exception as e:
            applog.log(0, "AN ERROR occured while writing the log " + str(e))
            return False


# opens the file at the given path
# returns a JLogFile if successful a string if the version is not the newest one and None if it is not a jlog file
def open_file(g: fm.open_grant) -> JLogFile | None:
    try:
        return JLogFile(g)
    except Exception as e:
        log(0, f"a error occured while opening the jlog file: {e}")
        return None


# when upgrading a file we want a file that is the upgrade from a old format to the newest format
# this upgrade procedure NEEDS to be easily adaptable to upgrade to newer versions of jlog that might come in the future
# the upgrade NEEDS to guarantee the following principles
# in case ANY failure occurs the unupgraded version file needs to be recoverable from the files that are now stored on disk!!!!!
# TODO what do we mean by recoverable

# approach3
"""
    approach 1 but we are not "restricted" to impement only methods from one version 2 aanother
    we build up a DAG Graph that
        each node represents a version 
        each edge represents a implemented update method that updates a file from one format to another
            every edge (A,B) also stores if the conversion from A to B is lossles, ergo if we can recover all the infromation stored in A from the jlog versio B (provided that you dont start modifying the B file)
                TODO define what exactly we mean by information 
    on can then do a depth first search to try to find a lossles path of converting a file of version C to a file of version D 
    (during development it would also be a good idea if there to check if all files that can theoretically be losslessly converted from one type to antoher actually can be losslessly converted)
    a interesting question here is about how/if we should guarantee that no matter what path you take to convert or unconvert a file the result stays the same 
    TODO It should be noted that as of right no i consider it ok a upgrade from one file version to another "increases information" 
        - for example says i upgrade from version v2 to v3 and in the v3 file we store the new information that the file was updated from version v2 to v3 at datetime X    

    we need atomicity
        either the update happend or did not happen 
            A file that is in a inbetween state between two versions CAN NOT BE CONSIDERD VALID IN ANY OF THE TWO VERSIONS
    when a upgrade fails we want to be able to recover a valid file (either in the version prior to the update or in the version we are updating to)
        - this means:
            i open a file. Its not a valid jlog file in any version. I need to see if it is a "in between" file for a update between versions and recover a valid file(either in the version prior to the update or in the version we are updating to)
    
    what version should a file recover to?
        depending on the way you implemented updating ans when the failure occured it is not possible to decide always
        one thing that is interesting thinking about is specifying/standardizig the update process
            - if programms implement the updating process differently then they cant recover eachoters "in between" files
            another thing that is interessting to think about is that in case of a failure it should be as easy as possible for a user to realize that there has been a failure when updating 
                - for example if backup information for a file is stored somewhere is could be preferable to store it besides the file itself so that if a failure happens and the user looks at the file he also sees a file beside it with a telling name that indicates that there has been a failure             
"""


import typing
from typing import Callable


class conversion:
    def __init__(self, func, frm, to, lossless):
        self.converter: Callable[[fm.lock_grant], tuple[Exception | None]] = (
            func  # TODO do the typehinting for a secure converter function that can convert any file to another file
        )
        self.conv_from: str = frm
        self.conv_to: str = to
        self.lossless: str = lossless


class conversions_graph:
    def __init__(self, conversions):
        self.versions: dict[str, dict[str, list[conversion]]] = {}
        self.conversions = []
        self.INGOING = "ingoing"
        self.OUTGOING = "outgoing"
        for conv in conversions:
            self.add(conv)

    # this builds up a graph structure that does not get modifyed
    def add(s, conv_opt: conversion) -> typing.Self:
        if conv_opt == None:
            return s
        # TODO see if this check is ok, i mean maybe there are other values besides none that we should check for
        if (
            conv_opt.conv_from == None
            or conv_opt.conv_to == None
            or conv_opt.converter == None
        ):
            return s
        s.conversions.append(conv_opt)
        frm = conv_opt.conv_from
        if frm not in s.versions:
            s.versions[frm] = {s.INGOING: [], s.OUTGOING: []}
        frm_node = s.versions[frm]
        frm_node[s.OUTGOING].append(conv_opt)
        to = conv_opt.conv_to
        if to not in s.versions:
            s.versions[to] = {s.INGOING: [], s.OUTGOING: []}
        to_node = s.versions[to]
        to_node[s.INGOING].append(conv_opt)
        return s

    def get_conversions_from(s, version) -> list[conversion]:
        return s.versions[version][s.OUTGOING]

    def get_conversions_to(s, version):
        return s.versions[version][s.INGOING]


conv_options = conversions_graph(
    [
        conversion(
            update_v2_0_to_v2_1_lossles,
            JLOG2_0_VERSIONSTR,
            JLOG2_1_VERSIONSTR,
            lossless=True,
        )
    ]
)


def __filter_conversions(edges: list[conversion], lossless) -> list[conversion]:
    res: list[conversion] = []
    for e in edges:
        if e.lossless == lossless:
            res.append(e)
    return res


# TODO this algorithm assumes no modification of the graph at runtime
def find_shortest_lossless_conversion_path(
    conv_opts: conversions_graph, frm: str | None, to: str | None
) -> list[conversion] | Exception:
    if to not in conv_opts.versions:
        return Exception(
            f'the version you want to find a upgrade path to: "{to}" does not exist'
        )
    if frm not in conv_opts.versions:
        return Exception(
            f'the version you want to find a upgrade path to: "{frm}" does not exist'
        )
    if frm == to:
        return []
    searched_nodes: dict[str, None | conversion] = {frm: None}
    discovery_edges = __filter_conversions(conv_opts.get_conversions_from(frm), True)

    while True:
        print(discovery_edges)
        new_discovered_edges = []
        if len(discovery_edges) == 0:
            return Exception(
                f"could not find any lossless upgrade path in upgrade possibilities that the application has for now"
            )
        for e in discovery_edges:
            if e.conv_to == to:
                res = [e]
                cur = e.conv_from
                while cur != frm:
                    newe: conversion = searched_nodes[cur]
                    res.append(newe)
                    cur = newe.conv_from
                res.reverse()
                print("DEBUG RETURNING THIS SHIT: " + str(res))
                return res
            if e.conv_to in searched_nodes:
                continue
            new_edges = __filter_conversions(
                conv_opts.get_conversions_from(e.conv_to), True
            )
            new_discovered_edges += new_edges
            searched_nodes[e.conv_to] = e
        discovery_edges = new_discovered_edges


def upgrade_to_latest_version(lock_grant: fm.lock_grant) -> Exception | None:
    cur_version = determine_version(lock_grant)
    conversions = find_shortest_lossless_conversion_path(
        conv_options, cur_version, NEWEST_JLOG_VERSION
    )
    if conversions == []:
        return None
    if isinstance(conversions, Exception):
        return Exception(
            f"Error, could not find upgrade path. The Error is: {conversions}"
        )
    for conv in conversions:
        err = conv.converter(
            lock_grant
        )  # TODO this depends on the call strucutre of the converter, if the arguments of the converter change this has to be updates
        if err:
            return Exception(
                "TODO here whe sould return the actual recieved exception instead of this thingy"
            )
    # TODO what about ensuring that a file stays locked between conversions so no shit can happen?
    return
