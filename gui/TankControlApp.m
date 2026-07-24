classdef TankControlApp < matlab.apps.AppBase

    properties (Access = public)
        UIFigure         matlab.ui.Figure
        LevelErrorDD      matlab.ui.control.DropDown
        TempErrorDD       matlab.ui.control.DropDown
        RateLevelErrorDD  matlab.ui.control.DropDown
        RateTempErrorDD   matlab.ui.control.DropDown
        VolatilityDD      matlab.ui.control.DropDown
        EvaluateButton    matlab.ui.control.Button
        ResultsTable      matlab.ui.control.Table
        Conn                      % sqlite connection
        QueryStatement    string
    end

    methods (Access = public)

        function app = TankControlApp()
            here = fileparts(mfilename('fullpath'));
            repoRoot = fileparts(here);
            addpath(fullfile(repoRoot, 'scripts'));

            dbPath = fullfile(repoRoot, 'tank_control', 'tank_control.db');
            if ~isfile(dbPath)
                build_databases();
            end
            app.Conn = sqlite(dbPath);

            statements = split_sql_statements(fullfile(repoRoot, 'tank_control', 'queries.sql'));
            app.QueryStatement = string(statements{1});

            createComponents(app);
        end

        function delete(app)
            if ~isempty(app.Conn) && isopen(app.Conn)
                close(app.Conn);
            end
        end

        function evaluate(app)
            facts = [3, app.LevelErrorDD.Value; ...
                     4, app.TempErrorDD.Value; ...
                     7, app.RateLevelErrorDD.Value; ...
                     8, app.RateTempErrorDD.Value; ...
                     9, app.VolatilityDD.Value];

            execute(app.Conn, 'DELETE FROM available_facts');
            values = strjoin(compose('(%d,%d)', facts(:,1), facts(:,2)), ',');
            execute(app.Conn, "INSERT INTO available_facts VALUES " + values);

            result = fetch(app.Conn, app.QueryStatement);
            app.ResultsTable.Data = result;
        end
    end

    methods (Access = private)

        function createComponents(app)
            app.UIFigure = uifigure('Name', 'Tank Control Action Advisor', 'Position', [100 100 640 420]);

            grid = uigridlayout(app.UIFigure, [7 2]);
            grid.RowHeight = {30, 30, 30, 30, 30, 36, '1x'};
            grid.ColumnWidth = {180, '1x'};

            uilabel(grid, 'Text', 'Level Error');
            app.LevelErrorDD = uidropdown(grid, ...
                'Items', {'Negative', 'Zero', 'Positive'}, 'ItemsData', [1 2 3]);

            uilabel(grid, 'Text', 'Temperature Error');
            app.TempErrorDD = uidropdown(grid, ...
                'Items', {'Negative', 'Zero', 'Positive'}, 'ItemsData', [1 2 3]);

            uilabel(grid, 'Text', 'Rate of Level Error');
            app.RateLevelErrorDD = uidropdown(grid, ...
                'Items', {'Negative', 'Zero', 'Positive'}, 'ItemsData', [1 2 3]);

            uilabel(grid, 'Text', 'Rate of Temperature Error');
            app.RateTempErrorDD = uidropdown(grid, ...
                'Items', {'Negative', 'Zero', 'Positive'}, 'ItemsData', [1 2 3]);

            uilabel(grid, 'Text', 'Volatility');
            app.VolatilityDD = uidropdown(grid, ...
                'Items', {'Small', 'Large'}, 'ItemsData', [1 2]);

            app.EvaluateButton = uibutton(grid, 'Text', 'Evaluate', ...
                'ButtonPushedFcn', @(~,~) app.evaluate());
            app.EvaluateButton.Layout.Row = 6;
            app.EvaluateButton.Layout.Column = [1 2];

            app.ResultsTable = uitable(grid, 'ColumnName', {'EVID','LID','Description'});
            app.ResultsTable.Layout.Row = 7;
            app.ResultsTable.Layout.Column = [1 2];
        end
    end
end
