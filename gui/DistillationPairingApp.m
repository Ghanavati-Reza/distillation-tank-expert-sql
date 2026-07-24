classdef DistillationPairingApp < matlab.apps.AppBase

    properties (Access = public)
        UIFigure          matlab.ui.Figure
        ModeDD            matlab.ui.control.DropDown
        VapTopDD          matlab.ui.control.DropDown
        PrangeDD          matlab.ui.control.DropDown
        NonCondDD         matlab.ui.control.DropDown
        RRDD              matlab.ui.control.DropDown
        BRDD              matlab.ui.control.DropDown
        RRBRCompDD        matlab.ui.control.DropDown
        DesProDD          matlab.ui.control.DropDown
        DesProLabel       matlab.ui.control.Label
        EvaluateButton    matlab.ui.control.Button
        ResultsTable      matlab.ui.control.Table
        ImagePanel        matlab.ui.container.GridLayout
        Conn                      % sqlite connection
        RepoRoot          string
        TwoPointQuery     string
        OnePointQuery     string
    end

    methods (Access = public)

        function app = DistillationPairingApp()
            here = fileparts(mfilename('fullpath'));
            app.RepoRoot = string(fileparts(here));
            addpath(fullfile(app.RepoRoot, 'scripts'));

            dbPath = fullfile(app.RepoRoot, 'distillation_pairing', 'distillation_pairing.db');
            if ~isfile(dbPath)
                build_databases();
            end
            app.Conn = sqlite(dbPath);

            statements = split_sql_statements(fullfile(app.RepoRoot, 'distillation_pairing', 'queries.sql'));
            app.TwoPointQuery = string(statements{1});
            app.OnePointQuery = string(statements{2});

            createComponents(app);
            updateMode(app);
        end

        function delete(app)
            if ~isempty(app.Conn) && isopen(app.Conn)
                close(app.Conn);
            end
        end

        function updateMode(app)
            isOnePoint = strcmp(app.ModeDD.Value, 'one_point');
            app.DesProDD.Enable = isOnePoint;
            app.DesProLabel.Enable = isOnePoint;
        end

        function evaluate(app)
            isOnePoint = strcmp(app.ModeDD.Value, 'one_point');

            facts = [1, app.VapTopDD.Value; ...
                     2, app.PrangeDD.Value; ...
                     3, app.NonCondDD.Value; ...
                     5, app.RRDD.Value; ...
                     6, app.BRDD.Value; ...
                     7, app.RRBRCompDD.Value];
            if isOnePoint
                facts = [facts; 8, app.DesProDD.Value];
                query = app.OnePointQuery;
            else
                query = app.TwoPointQuery;
            end

            execute(app.Conn, 'DELETE FROM available_facts');
            values = strjoin(compose('(%d,%d)', facts(:,1), facts(:,2)), ',');
            execute(app.Conn, "INSERT INTO available_facts VALUES " + values);

            result = fetch(app.Conn, query);
            app.ResultsTable.Data = result;

            showImages(app, result);
        end
    end

    methods (Access = private)

        function showImages(app, result)
            delete(app.ImagePanel.Children);
            n = height(result);
            if n == 0
                return
            end
            app.ImagePanel.ColumnWidth = repmat({'1x'}, 1, n);
            for i = 1:n
                addr = result.address(i);
                if ismissing(addr) || addr == ""
                    continue
                end
                panel = uipanel(app.ImagePanel);
                panel.Layout.Column = i;
                pg = uigridlayout(panel, [2 1]);
                pg.RowHeight = {40, '1x'};
                lbl = uilabel(pg, 'Text', result.description(i), 'WordWrap', 'on');
                lbl.Layout.Row = 1;
                imgPath = fullfile(app.RepoRoot, 'distillation_pairing', addr);
                im = uiimage(pg, 'ImageSource', char(imgPath), 'ScaleMethod', 'fit');
                im.Layout.Row = 2;
            end
        end

        function createComponents(app)
            app.UIFigure = uifigure('Name', 'Distillation Pairing Advisor', 'Position', [100 100 900 640]);

            outer = uigridlayout(app.UIFigure, [2 1]);
            outer.RowHeight = {300, '1x'};

            form = uigridlayout(outer, [9 2]);
            form.RowHeight = repmat({30}, 1, 9);
            form.ColumnWidth = {220, '1x'};

            uilabel(form, 'Text', 'Control Mode');
            app.ModeDD = uidropdown(form, ...
                'Items', {'Two-Point Control', 'One-Point Control'}, ...
                'ItemsData', {'two_point', 'one_point'}, ...
                'ValueChangedFcn', @(~,~) app.updateMode());

            uilabel(form, 'Text', 'Vapor in Top Product');
            app.VapTopDD = uidropdown(form, ...
                'Items', {'Neglectable', 'Considerable'}, 'ItemsData', [1 2]);

            uilabel(form, 'Text', 'Pressure Range');
            app.PrangeDD = uidropdown(form, ...
                'Items', {'Sub-atmospheric', 'Atmospheric or above'}, 'ItemsData', [1 2]);

            uilabel(form, 'Text', 'Non-Condensables in Venting Flow');
            app.NonCondDD = uidropdown(form, ...
                'Items', {'Neglectable', 'Considerable'}, 'ItemsData', [1 2]);

            uilabel(form, 'Text', 'Reflux Ratio');
            app.RRDD = uidropdown(form, ...
                'Items', {'Small', 'Medium', 'Large'}, 'ItemsData', [1 2 3]);

            uilabel(form, 'Text', 'Boilup Ratio');
            app.BRDD = uidropdown(form, ...
                'Items', {'Small', 'Medium', 'Large'}, 'ItemsData', [1 2 3]);

            uilabel(form, 'Text', 'BR/2 Compared to RR');
            app.RRBRCompDD = uidropdown(form, ...
                'Items', {'Bigger', 'Smaller'}, 'ItemsData', [1 2]);

            app.DesProLabel = uilabel(form, 'Text', 'Desired Product (one-point only)');
            app.DesProDD = uidropdown(form, ...
                'Items', {'Top', 'Bottom'}, 'ItemsData', [1 2]);

            app.EvaluateButton = uibutton(form, 'Text', 'Evaluate', ...
                'ButtonPushedFcn', @(~,~) app.evaluate());
            app.EvaluateButton.Layout.Row = 9;
            app.EvaluateButton.Layout.Column = [1 2];

            lower = uigridlayout(outer, [2 1]);
            lower.RowHeight = {110, '1x'};

            app.ResultsTable = uitable(lower, ...
                'ColumnName', {'EVID','LID','Description','Address'});
            app.ResultsTable.Layout.Row = 1;

            app.ImagePanel = uigridlayout(lower, [1 1]);
            app.ImagePanel.Layout.Row = 2;
        end
    end
end
