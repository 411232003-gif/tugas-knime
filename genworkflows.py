#!/usr/bin/env python3
"""Generate KNIME workflow directories (workflow.knime + node settings.xml)."""
import os, html, sys

WS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "knime-workspace")
DATASETS_DIR = os.path.dirname(os.path.abspath(__file__))

XHDR = '<?xml version="1.0" encoding="UTF-8"?>\n<config xmlns="http://www.knime.org/2008/09/XMLConfig" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.knime.org/2008/09/XMLConfig http://www.knime.org/XMLConfig_2008_09.xsd"'

def esc(s):
    return html.escape(str(s), quote=True)

def entry(key, typ, val, null=False):
    if null:
        return f'<entry key="{key}" type="{typ}" isnull="true" value=""/>'
    return f'<entry key="{key}" type="{typ}" value="{esc(val)}"/>'

def arr(parent, items, typ):
    s = [f'<config key="{parent}">', entry("array-size", "xint", len(items))]
    for i, v in enumerate(items):
        s.append(entry(str(i), typ, v))
    s.append('</config>')
    return "\n".join(s)

def cfg_arr(parent, items):
    s = [f'<config key="{parent}">', entry("array-size", "xint", len(items))]
    for i, v in enumerate(items):
        s.append(f'<config key="{i}">\n{v}\n</config>')
    s.append('</config>')
    return "\n".join(s)

def internals(key, smid, enabled=True):
    return (f'<config key="{key}_Internals">\n'
            f'{entry("SettingsModelID","xstring",smid)}\n'
            f'{entry("EnabledStatus","xboolean","true" if enabled else "false")}\n</config>')

def colfilter(key, included, excluded, enforce="EnforceExclusion", typelist="", wrap=True):
    tl = "".join(f'<entry key="{t}" type="xboolean" value="false"/>' for t in typelist.split()) if typelist else ""
    return (f'{internals(key,"SMID_columnfilter") if wrap else ""}\n<config key="{key}">\n'
            f'{entry("filter-type","xstring","STANDARD")}\n'
            f'{arr("included_names",included,"xstring")}\n'
            f'{arr("excluded_names",excluded,"xstring")}\n'
            f'{entry("enforce_option","xstring",enforce)}\n'
            f'<config key="name_pattern">{entry("pattern","xstring","")}{entry("type","xstring","Wildcard")}{entry("caseSensitive","xboolean","true")}</config>\n'
            f'<config key="datatype"><config key="typelist">{tl}</config></config>\n</config>')

def strcol_incl(key, included, excluded):
    return (f'{internals(key,"SMID_filterString")}\n<config key="{key}">\n'
            f'{arr("InclList",included,"xstring")}\n'
            f'{arr("ExclList",excluded,"xstring")}\n'
            f'{entry("keep_all_columns_selected","xboolean","false")}\n</config>')

# ---------- node model builders ----------

def cell_class(java_type):
    return {"java.lang.Integer":"org.knime.core.data.def.IntCell",
            "java.lang.String":"org.knime.core.data.def.StringCell",
            "java.lang.Double":"org.knime.core.data.def.DoubleCell"}[java_type]

def conv(java_type):
    if java_type == "java.lang.Integer":
        return ("org.knime.core.data.def.IntCell$IntCellFactory.create(class java.lang.Integer)",
                "java.lang.Integer","Number (integer)","Integer",
                "class java.lang.Integer->java.lang.Integer","java.lang.Integer","java.lang.Integer","java.lang.Integer")
    if java_type == "java.lang.Double":
        return ("org.knime.core.data.def.DoubleCell$DoubleCellFactory.create(class java.lang.Double)",
                "java.lang.Double","Number (double)","Double",
                "class java.lang.Double->java.lang.Double","java.lang.Double","java.lang.Double","java.lang.Double")
    return ("org.knime.core.data.def.StringCell$StringCellFactory.createCell(class java.lang.String)",
            "java.lang.String","String","String",
            "class java.lang.String->java.lang.String","java.lang.String","java.lang.String","java.lang.String")

def spec_entry(name, jtype):
    return f'<entry key="name" type="xstring" value="{esc(name)}"/>\n<entry key="has_type" type="xboolean" value="true"/>\n<config key="type">{entry("class","xstring",jtype)}</config>'

def prod_path(jtype):
    c,src,dst,nm,p,ps,pd,pn = conv(jtype)
    return (f'<config key="production_path">\n{entry("_converter","xstring",c)}\n'
            f'{entry("_converter_src","xstring",src)}\n{entry("_converter_dst","xstring",dst)}\n'
            f'{entry("_converter_name","xstring",nm)}\n<config key="_converter_config"/>\n'
            f'{entry("_producer","xstring",p)}\n{entry("_producer_src","xstring",ps)}\n'
            f'{entry("_producer_dst","xstring",pd)}\n{entry("_producer_name","xstring",pn)}\n'
            f'<config key="_producer_config"/>\n</config>')

def m_csv_reader(fname, columns, wf_dir=None):
    """columns: list of (name, java_type)."""
    if wf_dir:
        data_rel = os.path.join(wf_dir, "data", fname)
    else:
        data_rel = fname
    indiv_cols = "\n".join(f'<config key="{i}">\n{spec_entry(n,t)}\n</config>' for i,(n,t) in enumerate(columns))
    trans_cols = []
    for i,(n,t) in enumerate(columns):
        trans_cols.append(f'<config key="{i}">\n<config key="external_spec">\n{spec_entry(n,t)}\n</config>\n'
                          f'{entry("name","xstring",n)}\n{entry("keep","xboolean","true")}\n'
                          f'{entry("position","xint",i)}\n{prod_path(t)}\n</config>')
    model = f'''
<config key="settings">
<config key="file_selection_Internals">
{entry("SettingsModelID","xstring","SMID_ReaderFileChooser")}
{entry("EnabledStatus","xboolean","true")}
</config>
<config key="file_selection">
<config key="file_system_chooser__Internals">
{entry("has_fs_port","xboolean","false")}
{entry("overwritten_by_variable","xboolean","false")}
{entry("convenience_fs_category","xstring","LOCAL")}
{entry("relative_to","xstring","knime.workflow.data")}
{entry("mountpoint","xstring","LOCAL")}
{entry("custom_url_timeout","xint",1000)}
{entry("connected_fs","xboolean","true")}
</config>
<config key="path">
{entry("location_present","xboolean","true")}
{entry("file_system_type","xstring","LOCAL")}
{entry("path","xstring",data_rel)}
</config>
<config key="filter_mode_Internals">
{entry("SettingsModelID","xstring","SMID_FilterMode")}
{entry("EnabledStatus","xboolean","true")}
</config>
<config key="filter_mode">
{entry("filter_mode","xstring","FILE")}
{entry("include_subfolders","xboolean","false")}
<config key="filter_options">
{entry("filter_files_extension","xboolean","false")}
{entry("files_extension_expression","xstring","")}
{entry("files_extension_case_sensitive","xboolean","false")}
{entry("filter_files_name","xboolean","false")}
{entry("files_name_expression","xstring","*")}
{entry("files_name_case_sensitive","xboolean","false")}
{entry("files_name_filter_type","xstring","WILDCARD")}
{entry("include_hidden_files","xboolean","false")}
{entry("include_special_files","xboolean","true")}
{entry("filter_folders_name","xboolean","false")}
{entry("folders_name_expression","xstring","*")}
{entry("folders_name_case_sensitive","xboolean","false")}
{entry("folders_name_filter_type","xstring","WILDCARD")}
{entry("include_hidden_folders","xboolean","false")}
{entry("follow_links","xboolean","true")}
</config>
</config>
</config>
{entry("has_column_header","xboolean","true")}
{entry("has_row_id","xboolean","false")}
{entry("support_short_data_rows","xboolean","false")}
{entry("skip_empty_data_rows","xboolean","false")}
{entry("prepend_file_idx_to_row_id","xboolean","false")}
{entry("comment_char","xstring","#")}
{entry("column_delimiter","xstring",",")}
{entry("quote_char","xstring",'"')}
{entry("quote_escape_char","xstring",'"')}
{entry("use_line_break_row_delimiter","xboolean","true")}
{entry("row_delimiter","xstring","%%00010")}
{entry("autodetect_buffer_size","xint",1048576)}
</config>
<config key="table_spec_config_Internals">
{entry("version","xstring","V4_4")}
<config key="individual_specs">
<config key="{esc(data_rel)}">
{entry("num_columns","xint",len(columns))}
{indiv_cols}
</config>
</config>
<config key="table_transformation">
<config key="columns">
{"".join(trans_cols)}
{entry("num_columns","xint",len(columns))}
{arr("intersection_indices",list(range(len(columns))),"xint")}
</config>
{entry("skip_empty_columns","xboolean","false")}
{entry("enforce_types","xboolean","true")}
{entry("column_filter_mode","xstring","UNION")}
<config key="unknown_columns_transformation">
{entry("position","xint",len(columns))}
{entry("keep","xboolean","true")}
{entry("force_type","xboolean","false")}
</config>
</config>
{entry("source_group_id","xstring",data_rel)}
<config key="config_id">
<config key="multi_table_read">
<config key="settings">
{entry("has_column_header","xboolean","true")}
{entry("has_row_id","xboolean","false")}
{entry("comment_char","xstring","#")}
{entry("column_delimiter","xstring",",")}
{entry("quote_char","xstring",'"')}
{entry("quote_escape_char","xstring",'"')}
{entry("row_delimiter","xstring","%%00010")}
{entry("use_line_break_row_delimiter","xboolean","true")}
</config>
<config key="advanced_settings">
{entry("quote_option","xstring","REMOVE_QUOTES_AND_TRIM")}
{entry("replace_empty_quotes_with_missing","xboolean","true")}
{entry("limit_data_rows_scanned","xboolean","true")}
{entry("max_data_rows_scanned","xlong",10000)}
{entry("thousands_separator","xstring","%%00000")}
{entry("decimal_separator","xstring",".")}
</config>
<config key="encoding">
{entry("charset","xstring","",True)}
</config>
<config key="limit_rows">
{entry("skip_lines","xboolean","false")}
{entry("number_of_lines_to_skip","xlong",1)}
{entry("skip_data_rows","xboolean","false")}
{entry("number_of_rows_to_skip","xlong",1)}
</config>
</config>
</config>
</config>
<config key="advanced_settings">
{entry("spec_merge_mode_Internals","xstring","UNION")}
{entry("fail_on_differing_specs","xboolean","true")}
{entry("append_path_column_Internals","xboolean","false")}
{entry("path_column_name_Internals","xstring","Path")}
{entry("limit_data_rows_scanned","xboolean","true")}
{entry("max_data_rows_scanned","xlong",10000)}
{entry("save_table_spec_config_Internals","xboolean","true")}
{entry("limit_memory_per_column","xboolean","true")}
{entry("maximum_number_of_columns","xint",8192)}
{entry("quote_option","xstring","REMOVE_QUOTES_AND_TRIM")}
{entry("replace_empty_quotes_with_missing","xboolean","true")}
{entry("thousands_separator","xstring","%%00000")}
{entry("decimal_separator","xstring",".")}
</config>
<config key="limit_rows">
{entry("skip_lines","xboolean","false")}
{entry("number_of_lines_to_skip","xlong",1)}
{entry("skip_data_rows","xboolean","false")}
{entry("number_of_rows_to_skip","xlong",1)}
{entry("limit_data_rows","xboolean","false")}
{entry("max_rows","xlong",50)}
</config>
<config key="encoding">
{entry("charset","xstring","",True)}
</config>'''
    factory = "org.knime.base.node.io.filehandling.csv.reader.CSVTableReaderNodeFactory"
    return model, factory, "org.knime.base", "KNIME Base Nodes", "CSV Reader", 1

def m_numeric_outliers(cols, est="R_3", k=1.5, treatment="Remove outlier rows"):
    model = f'''
{internals("estimation-type","SMID_string")}
{entry("estimation-type","xstring",est)}
{colfilter("groups-list",[],[])}
{internals("memory-policy","SMID_boolean")}
{entry("memory-policy","xboolean","false")}
{colfilter("outlier-list",cols,[],enforce="EnforceInclusion")}
{internals("iqr-scalar","SMID_double")}
{entry("iqr-scalar","xdouble",k)}
{internals("use-groups","SMID_boolean")}
{entry("use-groups","xboolean","false")}
{internals("replacement-strategy","SMID_string",False)}
{entry("replacement-strategy","xstring","Missing values")}
{internals("outlier-treatment","SMID_string")}
{entry("outlier-treatment","xstring",treatment)}
{internals("detection-option","SMID_string")}
{entry("detection-option","xstring","All outliers")}
{internals("update-domain","SMID_boolean")}
{entry("update-domain","xboolean","false")}
{internals("use-heuristic","SMID_string")}
{entry("use-heuristic","xstring","false")}'''
    factory = "org.knime.base.node.stats.outlier.handler.NumericOutliersNodeFactory"
    return model, factory, "org.knime.stats", "KNIME Statistic Nodes", "Numeric Outliers", 3

def m_colfilter(keep, drop):
    model = colfilter("column-filter", keep, drop, wrap=False)
    factory = "org.knime.base.node.preproc.filter.column.DataColumnSpecFilterNodeFactory"
    return model, factory, "org.knime.base", "KNIME Base Nodes", "Column Filter", 1

def m_correlation(cols):
    model = f'''
{colfilter("include-list",cols,[],enforce="EnforceInclusion")}
{internals("possibleValuesCount","SMID_integer")}
{entry("possibleValuesCount","xint",50)}'''
    factory = "org.knime.base.node.preproc.correlation.compute.CorrelationComputeNodeFactory"
    return model, factory, "org.knime.base", "KNIME Base Nodes", "Linear Correlation", 2

def m_kmeans(features, excluded, k=3):
    model = f'''
{internals("nrClusters","SMID_integer")}
{entry("nrClusters","xint",k)}
{internals("maxNrIterations","SMID_integer")}
{entry("maxNrIterations","xint",99)}
{strcol_incl("cfgColmns",features,excluded)}
{internals("enableHilite","SMID_boolean")}
{entry("enableHilite","xboolean","false")}'''
    factory = "org.knime.base.node.mine.cluster.kmeans.ClusterNodeFactory2"
    return model, factory, "org.knime.base", "KNIME Base Nodes", "k-Means", 3

def m_colormanager(col, values):
    vals = []
    for v in values:
        vals.append(f'{entry("datacell","xstring","org.knime.core.data.def.StringCell")}\n'
                    f'<config key="org.knime.core.data.def.StringCell">{entry("StringCell","xstring",v)}</config>')
    colors = [-12566464, -1893860, -5154520, -9814630]
    color_entries = "\n".join(entry(f"{v}","xint",colors[i % len(colors)]) for i,v in enumerate(values))
    model = f'''
{entry("selected_column","xstring",col)}
{entry("is_nominal","xboolean","true")}
{entry("palette_option","xstring","custom_set")}
{color_entries}
{cfg_arr("values",vals)}'''
    factory = "org.knime.base.node.viz.property.color.ColorManager2NodeFactory"
    return model, factory, "org.knime.base", "KNIME Base Nodes", "Color Manager", 2

def m_scatter(x, y):
    model = f'''
{entry("hideInWizard","xboolean","false")}
{entry("generateImage","xboolean","true")}
{entry("showLegend","xboolean","true")}
{entry("autoRange","xboolean","true")}
{entry("useDomainInformation","xboolean","false")}
{entry("showGrid","xboolean","true")}
{entry("showCrosshair","xboolean","false")}
{entry("snapToPoints","xboolean","false")}
{entry("resizeToWindow","xboolean","true")}
{entry("enableViewConfiguration","xboolean","true")}
{entry("enableTitleChange","xboolean","true")}
{entry("enableSubtitleChange","xboolean","true")}
{entry("enableXColumnChange","xboolean","true")}
{entry("enableYColumnChange","xboolean","true")}
{entry("enableXAxisLabelEdit","xboolean","true")}
{entry("enableYAxisLabelEdit","xboolean","true")}
{entry("enableDotSizeChange","xboolean","false")}
{entry("enableZooming","xboolean","true")}
{entry("enableDragZooming","xboolean","false")}
{entry("enablePanning","xboolean","true")}
{entry("showZoomResetButton","xboolean","false")}
{entry("enableSelection","xboolean","true")}
{entry("enableRectangleSelection","xboolean","true")}
{entry("enableLassoSelection","xboolean","false")}
{entry("chartTitle","xstring","Customer Segmentation (k-Means)")}
{entry("chartSubtitle","xstring","")}
{entry("xCol","xstring",x)}
{entry("yCol","xstring",y)}
{entry("maxRows","xint",2500)}
{entry("selectionColumnName","xstring","Selected (Scatter Plot)")}
{entry("xAxisLabel","xstring","")}
{entry("yAxisLabel","xstring","")}
{entry("xAxisMin","xstring","",True)}
{entry("xAxisMax","xstring","",True)}
{entry("yAxisMin","xstring","",True)}
{entry("yAxisMax","xstring","",True)}
{entry("dot_size","xstring","5")}
{entry("imageWidth","xint",800)}
{entry("imageHeight","xint",600)}
{entry("backgroundColor","xstring","rgba(255,255,255,1.0)")}
{entry("dataAreaColor","xstring","rgba(255,255,255,1.0)")}
{entry("gridColor","xstring","rgba(230,230,230,1.0)")}
{entry("displayFullscreenButton","xboolean","true")}
{entry("publishSelection","xboolean","true")}
{entry("subscribeSelection","xboolean","true")}
{entry("enableShowSelectedOnly","xboolean","true")}
{entry("subscribeFilter","xboolean","true")}
{entry("enableSwitchLegend","xboolean","false")}
{entry("showWarningInView","xboolean","true")}
{entry("reportOnMissingValues","xboolean","true")}
<config key="dateTimeFormats_Internals">
{entry("SettingsModelID","xstring","SMID_datetime")}
{entry("EnabledStatus","xboolean","true")}
</config>
<config key="dateTimeFormats">
<config key="globalDateTimeLocale_Internals">
{entry("SettingsModelID","xstring","SMID_string")}
{entry("EnabledStatus","xboolean","true")}
</config>
{entry("globalDateTimeLocale","xstring","en-US")}
{entry("globalDateTimeFormat","xstring","yyyy-MM-dd'T'HH:mm:ss.SSS")}
</config>
<config key="flowVariableName_Internals">
{entry("SettingsModelID","xstring","SMID_string")}
{entry("EnabledStatus","xboolean","true")}
</config>
{entry("flowVariableName","xstring","selection")}
{entry("warninReporter","xboolean","true")}'''
    factory = "org.knime.js.base.node.viz.plotter.scatterSelectionAppender.ScatterPlotNodeFactory"
    return model, factory, "org.knime.js.base", "KNIME JavaScript Views", "Scatter Plot", 2

def m_partition():
    model = f'''
{entry("method","xstring","Relative")}
{entry("samplingMethod","xstring","First")}
{entry("fraction","xdouble",0.7)}
{entry("count","xint",100)}
{entry("random_seed","xstring","",True)}
{entry("class_column","xstring","",True)}'''
    factory = "org.knime.base.node.preproc.partition.PartitionNodeFactory"
    return model, factory, "org.knime.base", "KNIME Base Nodes", "Partitioning", 2

def m_linreg(target, included, excluded):
    model = f'''
{entry("target","xstring",target)}
{colfilter("column_filter",included,excluded,enforce="EnforceInclusion",wrap=False)}
{entry("include_constant","xboolean","true")}
{entry("offset_value","xdouble",0.0)}
{entry("missing_value_handling","xstring","fail")}
{entry("scatter_plot_first_row","xint",1)}
{entry("scatter_plot_row_count","xint",20000)}'''
    factory = "org.knime.base.node.mine.regression.linear2.learner.LinReg2LearnerNodeFactory2"
    return model, factory, "org.knime.base", "KNIME Base Nodes", "Linear Regression Learner", 2

def m_regpredictor():
    model = f'''
{entry("has_custom_predicition_name","xboolean","false")}
{entry("custom_prediction_name","xstring","",True)}'''
    factory = "org.knime.base.node.mine.regression.predict3.RegressionPredictorNodeFactory2"
    return model, factory, "org.knime.base", "KNIME Base Nodes", "Regression Predictor", 1

def m_numscorer(ref, pred):
    model = f'''
{internals("reference","SMID_string")}
<config key="reference">
{entry("useRowID","xboolean","false")}
{entry("columnName","xstring",ref)}
</config>
{internals("predicted","SMID_string")}
<config key="predicted">
{entry("useRowID","xboolean","false")}
{entry("columnName","xstring",pred)}
</config>
{internals("override default output name","SMID_boolean")}
{entry("override default output name","xboolean","false")}
{internals("output column","SMID_string",False)}
{entry("output column","xstring",pred)}
{internals("name prefix for flowvars","SMID_string",False)}
{entry("name prefix for flowvars","xstring","")}
{internals("generate flow variables","SMID_boolean")}
{entry("generate flow variables","xboolean","false")}'''
    factory = "org.knime.base.node.mine.scorer.numeric.NumericScorerNodeFactory"
    return model, factory, "org.knime.base", "KNIME Base Nodes", "Numeric Scorer", 1

def m_csv_writer(outpath):
    model = f'''
<config key="settings">
<config key="file_chooser_settings_Internals">
{entry("SettingsModelID","xstring","SMID_WriterFileChooser")}
{entry("EnabledStatus","xboolean","true")}
</config>
<config key="file_chooser_settings">
<config key="file_system_chooser__Internals">
{entry("has_fs_port","xboolean","false")}
{entry("overwritten_by_variable","xboolean","false")}
{entry("convenience_fs_category","xstring","LOCAL")}
{entry("relative_to","xstring","knime.workflow")}
{entry("mountpoint","xstring","LOCAL")}
{entry("custom_url_timeout","xint",1000)}
{entry("connected_fs","xboolean","true")}
</config>
<config key="path">
{entry("location_present","xboolean","true")}
{entry("file_system_type","xstring","LOCAL")}
{entry("path","xstring",outpath)}
</config>
<config key="filter_mode_Internals">
{entry("SettingsModelID","xstring","SMID_FilterMode")}
{entry("EnabledStatus","xboolean","true")}
</config>
{entry("create_missing_folders","xboolean","true")}
{entry("if_path_exists","xstring","overwrite")}
</config>
{entry("column_delimiter","xstring",",")}
{entry("row_delimiter","xstring","",True)}
{entry("quote_char","xchar",'"')}
{entry("quote_escape_char","xchar",'"')}
{entry("write_column_header","xboolean","true")}
{entry("skip_column_header_on_append","xboolean","false")}
{entry("write_row_header","xboolean","false")}
</config>
<config key="advanced_settings">
{entry("missing_value_pattern","xstring","")}
{entry("compress_with_gzip","xboolean","false")}
{entry("quote_mode","xstring","STRINGS_ONLY")}
{entry("separator_replacement","xstring","")}
{entry("decimal_separator","xchar",".")}
{entry("use_scientific_format","xboolean","false")}
{entry("keep_trailing_zero_in_decimals","xboolean","false")}
</config>
<config key="comment_header_settings">
{entry("comment_line_marker","xstring","#")}
{entry("comment_indentation","xstring","%%00009")}
{entry("add_time_to_comment","xboolean","false")}
{entry("add_user_to_comment","xboolean","false")}
{entry("add_table_name_to_comment","xboolean","false")}
{entry("add_custom_text_to_comment","xboolean","false")}
{entry("custom_comment_text","xstring","")}
</config>
<config key="encoding">
{entry("character_set","xstring","",True)}
</config>'''
    factory = "org.knime.base.node.io.filehandling.csv.writer.CSVWriter2NodeFactory"
    return model, factory, "org.knime.base", "KNIME Base Nodes", "CSV Writer", 0

def m_math(expr, newcol):
    model = f'''
{entry("append_column","xboolean","false")}
{entry("replaced_column","xstring",newcol)}
{entry("expression","xstring",expr)}
{entry("convert_to_int","xboolean","false")}'''
    factory = "org.knime.ext.jep.JEPNodeFactory"
    return model, factory, "org.knime.ext.jep", "KNIME Math Expression Node", "Math Formula", 1

def m_groupby_agg(aggs):
    """aggs: list of (colname, cell_class, method). No group columns -> global totals."""
    names = [a[0] for a in aggs]
    types = [f'{entry("cell_class","xstring",a[1])}\n{entry("is_null","xboolean","false")}' for a in aggs]
    methods = [a[2] for a in aggs]
    miss = ["false"]*len(aggs)
    model = f'''
{strcol_incl("grouByColumns",[],names)}
{internals("maxNoneNumericalVals","SMID_integer")}
{entry("maxNoneNumericalVals","xint",10000)}
{internals("enableHilite","SMID_boolean")}
{entry("enableHilite","xboolean","false")}
{internals("valueDelimiter","SMID_string")}
{entry("valueDelimiter","xstring",", ")}
{internals("sortInMemory","SMID_boolean")}
{entry("sortInMemory","xboolean","false")}
{internals("columnNamePolicy","SMID_string")}
{entry("columnNamePolicy","xstring","Aggregation method (column name)")}
<config key="aggregationColumn">
{arr("columnNames",names,"xstring")}
{cfg_arr("columnTypes",types)}
{arr("aggregationMethod",methods,"xstring")}
{arr("inclMissingVals",miss,"xboolean")}
</config>
<config key="aggregationOperatorSettings"/>
<config key="patternAggregators"/>
<config key="dataTypeAggregators"/>
{internals("retainOrder","SMID_boolean")}
{entry("retainOrder","xboolean","false")}
{internals("inMemory","SMID_boolean")}
{entry("inMemory","xboolean","false")}
{internals("nodeVersion","SMID_integer")}
{entry("nodeVersion","xint",1)}'''
    factory = "org.knime.base.node.preproc.groupby.GroupByNodeFactory"
    return model, factory, "org.knime.base", "KNIME Base Nodes", "GroupBy", 1

# ---------- workflow writer ----------

def settings_xml(bundle, bundle_name, nodename, model, n_ports, factory):
    ports = "\n".join(
        f'<config key="port_{i}">\n{entry("index","xint",i)}\n{entry("port_dir_location","xstring","",True)}\n</config>'
        for i in range(1, n_ports+1))
    return f'''{XHDR} key="settings.xml">
{entry("node_file","xstring","settings.xml")}
<config key="flow_stack"/>
<config key="internal_node_subsettings">
{entry("memory_policy","xstring","CacheSmallInMemory")}
</config>
<config key="model">{model}
</config>
{entry("customDescription","xstring","",True)}
{entry("state","xstring","CONFIGURED")}
{entry("factory","xstring",factory)}
{entry("node-name","xstring",nodename)}
{entry("node-bundle-name","xstring",bundle_name)}
{entry("node-bundle-symbolic-name","xstring",bundle)}
{entry("node-bundle-vendor","xstring","KNIME AG, Zurich, Switzerland")}
{entry("node-bundle-version","xstring","5.8.3.v202603131159")}
{entry("node-feature-name","xstring","KNIME Base nodes")}
{entry("node-feature-symbolic-name","xstring","org.knime.features.base.feature.group")}
{entry("node-feature-vendor","xstring","KNIME AG, Zurich, Switzerland")}
{entry("node-feature-version","xstring","5.8.3.v202603131159")}
<config key="factory_settings"/>
{entry("name","xstring",nodename)}
{entry("hasContent","xboolean","false")}
{entry("isInactive","xboolean","false")}
<config key="ports">
{ports}
</config>
<config key="filestores">
{entry("file_store_location","xstring","",True)}
{entry("file_store_id","xstring","",True)}
</config>
</config>
'''

def write_workflow(wf_dir, wf_name, nodes, conns, author="411232003"):
    """nodes: list of dicts {id, dir, xml} ; conns: list of (src,dst,srcPort,dstPort)."""
    os.makedirs(wf_dir, exist_ok=True)
    nodes_cfg, node_xml_list = [], []
    for n in nodes:
        x, y = n["pos"]
        ncfg = f'''<config key="node_{n['id']}">
{entry("id","xint",n['id'])}
{entry("node_settings_file","xstring",n['dir']+"/settings.xml")}
{entry("node_is_meta","xboolean","false")}
{entry("node_type","xstring","NativeNode")}
{entry("ui_classname","xstring","org.knime.core.node.workflow.NodeUIInformation")}
<config key="ui_settings">
<config key="extrainfo.node.bounds">
{entry("array-size","xint",4)}
{entry("0","xint",x)}
{entry("1","xint",y)}
{entry("2","xint",113)}
{entry("3","xint",84)}
</config>
</config>
</config>'''
        nodes_cfg.append(ncfg)
    conns_cfg = []
    for i,(s,d,sp,dp) in enumerate(conns):
        conns_cfg.append(f'''<config key="connection_{i}">
{entry("sourceID","xint",s)}
{entry("destID","xint",d)}
{entry("sourcePort","xint",sp)}
{entry("destPort","xint",dp)}
{entry("ui_classname","xstring","org.knime.core.node.workflow.ConnectionUIInformation")}
<config key="ui_settings">
{entry("extrainfo.conn.bendpoints_size","xint",0)}
</config>
</config>''')
    wf = f'''{XHDR} key="workflow.knime">
    {entry("created_by","xstring","5.8.3.v202603131159")}
    {entry("created_by_nightly","xboolean","false")}
    {entry("version","xstring","4.1.0")}
    {entry("name","xstring","",True)}
    <config key="authorInformation">
        {entry("authored-by","xstring",author)}
        {entry("authored-when","xstring","2026-11-30 14:00:00 +0700")}
        {entry("lastEdited-by","xstring",author)}
        {entry("lastEdited-when","xstring","2026-11-30 14:00:00 +0700")}
    </config>
    {entry("customDescription","xstring","",True)}
    {entry("state","xstring","CONFIGURED")}
    <config key="workflow_credentials"/>
    <config key="nodes">
    {''.join(nodes_cfg)}
    </config>
    <config key="connections">
    {''.join(conns_cfg)}
    </config>
    <config key="workflow_editor_settings">
        {entry("workflow.editor.snapToGrid","xboolean","true")}
        {entry("workflow.editor.ShowGrid","xboolean","true")}
        {entry("workflow.editor.gridX","xint",20)}
        {entry("workflow.editor.gridY","xint",20)}
        {entry("workflow.editor.zoomLevel","xdouble",1.0)}
        {entry("workflow.editor.curvedConnections","xboolean","false")}
        {entry("workflow.editor.connectionWidth","xint",1)}
    </config>
</config>
'''
    with open(os.path.join(wf_dir, "workflow.knime"), "w") as f:
        f.write(wf)
    with open(os.path.join(wf_dir, ".savedWithData"), "w") as f:
        f.write("Do not delete this file!\nThis file serves to indicate that the workflow was written as part of the usual save routine (not exported).\n\nWorkflow was last saved by user %s\n" % author)
    with open(os.path.join(wf_dir, "workflowset.meta"), "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?><met:KNIMEMetaInfo xmlns:met="http://www.knime.org/2.9/metainfo">\n<met:element form="text" read-only="false" name="Author">%s</met:element>\n<met:element form="date" read-only="false" name="Creation Date">30/11/2026/14:00:00 +07:00</met:element>\n<met:element form="multiline" read-only="false" name="Comments"></met:element>\n</met:KNIMEMetaInfo>' % author)
    for n in nodes:
        nd = os.path.join(wf_dir, n["dir"])
        os.makedirs(nd, exist_ok=True)
        with open(os.path.join(nd, "settings.xml"), "w") as f:
            f.write(n["xml"])

def mknode(nid, spec, pos):
    model, factory, bundle, bundle_name, nodename, nports = spec
    xml = settings_xml(bundle, bundle_name, nodename, model, nports, factory)
    return {"id": nid, "dir": f"{nodename} (#{nid})", "xml": xml, "pos": pos}

INT = "java.lang.Integer"; STR = "java.lang.String"; DBL = "java.lang.Double"

def build():
    os.makedirs(WS, exist_ok=True)

    # ---- Soal 1 ----
    wf = os.path.join(WS, "Soal1_Sales_Outlier")
    nodes = [
        mknode(1, m_csv_reader("Sales_Data.csv",
              [("ID",INT),("Product",STR),("Category",STR),("Revenue",INT),("Quantity",INT)], wf), (100,300)),
        mknode(2, m_numeric_outliers(["Revenue"], est="R_3", k=1.5, treatment="Remove outlier rows"), (360,300)),
        mknode(3, m_groupby_agg([("Revenue","org.knime.core.data.def.IntCell","Mean")]), (360,100)),
        mknode(4, m_groupby_agg([("Revenue","org.knime.core.data.def.IntCell","Mean")]), (620,300)),
        mknode(5, m_csv_writer(os.path.join(wf,"results","mean_before.csv")), (620,100)),
        mknode(6, m_csv_writer(os.path.join(wf,"results","mean_after.csv")), (880,300)),
        mknode(7, m_csv_writer(os.path.join(wf,"results","cleaned_data.csv")), (620,400)),
        mknode(8, m_csv_writer(os.path.join(wf,"results","outlier_summary.csv")), (620,500)),
    ]
    write_workflow(wf, "Soal1_Sales_Outlier", nodes,
                   [(1,2,1,1),(1,3,1,1),(2,4,1,1),
                    (3,5,1,1),(4,6,1,1),(2,7,1,1),(2,8,2,1)])

    # ---- Soal 2 ----
    wf = os.path.join(WS, "Soal2_Employee_Correlation")
    nodes = [
        mknode(1, m_csv_reader("Employee_Performance.csv",
              [("ID",INT),("Age",INT),("Experience",INT),("Training_Hours",INT),("Projects",INT),("Performance",INT)], wf), (100,300)),
        mknode(2, m_colfilter(["Age","Experience","Training_Hours","Projects","Performance"],["ID"]), (360,300)),
        mknode(3, m_correlation(["Age","Experience","Training_Hours","Projects","Performance"]), (620,300)),
        mknode(4, m_csv_writer(os.path.join(wf,"results","correlation.csv")), (880,300)),
    ]
    write_workflow(wf, "Soal2_Employee_Correlation", nodes, [(1,2,1,1),(2,3,1,1),(3,4,1,1)])

    # ---- Soal 3 ----
    wf = os.path.join(WS, "Soal3_Customer_KMeans")
    nodes = [
        mknode(1, m_csv_reader("Customer_Segmentation.csv",
              [("ID",INT),("Age",INT),("Income",INT),("Spending_Score",INT)], wf), (100,300)),
        mknode(2, m_kmeans(["Age","Income","Spending_Score"],["ID"],k=3), (360,300)),
        mknode(3, m_colormanager("Cluster", ["cluster_0","cluster_1","cluster_2"]), (620,100)),
        mknode(4, m_csv_writer(os.path.join(wf,"results","clusters.csv")), (620,300)),
    ]
    write_workflow(wf, "Soal3_Customer_KMeans", nodes,
                   [(1,2,1,1),(2,3,1,1),(2,4,1,1)])

    # ---- Soal 4 ----
    wf = os.path.join(WS, "Soal4_HousePrice_Regression")
    nodes = [
        mknode(1, m_csv_reader("House_Price.csv",
              [("ID",INT),("Size_m2",INT),("Rooms",INT),("Distance_to_City",INT),("Price",INT)], wf), (100,300)),
        mknode(2, m_partition(), (360,300)),
        mknode(3, m_linreg("Price",["Size_m2","Rooms"],["ID","Distance_to_City","Price"]), (620,200)),
        mknode(4, m_regpredictor(), (880,300)),
        mknode(5, m_numscorer("Price","Prediction (Price)"), (1140,300)),
        mknode(6, m_csv_writer(os.path.join(wf,"results","scores.csv")), (1400,300)),
        mknode(7, m_csv_writer(os.path.join(wf,"results","predictions.csv")), (1140,400)),
    ]
    write_workflow(wf, "Soal4_HousePrice_Regression", nodes,
                   [(1,2,1,1),(2,3,1,1),(3,4,1,1),(2,4,2,2),(4,5,1,1),
                    (5,6,1,1),(4,7,1,1)])

    # ---- Soal 5 ----
    wf = os.path.join(WS, "Soal5_Production_WhatIf")
    nodes = [
        mknode(1, m_csv_reader("Production.csv",
              [("ID",INT),("Product",STR),("Revenue",INT),("Cost",INT)], wf), (100,300)),
        mknode(2, m_math("$Revenue$ - $Cost$","Profit"), (360,300)),
        mknode(3, m_math("$Revenue$ - ($Cost$ * 1.1)","Profit_simulasi"), (620,300)),
        mknode(4, m_groupby_agg([("Profit","org.knime.core.data.def.DoubleCell","Sum"),
                                 ("Profit_simulasi","org.knime.core.data.def.DoubleCell","Sum")]), (880,300)),
        mknode(5, m_csv_writer(os.path.join(wf,"results","profit_table.csv")), (880,100)),
        mknode(6, m_csv_writer(os.path.join(wf,"results","profit_totals.csv")), (1140,300)),
    ]
    write_workflow(wf, "Soal5_Production_WhatIf", nodes,
                   [(1,2,1,1),(2,3,1,1),(3,4,1,1),(3,5,1,1),(4,6,1,1)])

    # copy datasets into each workflow data/ dir
    import shutil
    data_map = {
        "Soal1_Sales_Outlier": "Sales_Data.csv",
        "Soal2_Employee_Correlation": "Employee_Performance.csv",
        "Soal3_Customer_KMeans": "Customer_Segmentation.csv",
        "Soal4_HousePrice_Regression": "House_Price.csv",
        "Soal5_Production_WhatIf": "Production.csv",
    }
    for w, csv in data_map.items():
        dd = os.path.join(WS, w, "data")
        os.makedirs(dd, exist_ok=True)
        shutil.copy(os.path.join(DATASETS_DIR, csv), os.path.join(dd, csv))
    print("DONE ->", WS)

if __name__ == "__main__":
    build()
