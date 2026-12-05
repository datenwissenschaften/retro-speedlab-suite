Feature: Auto compaction rewrites only small files
  As the owner of RetroSpeedLab
  I want a stream merge to write only its new rows to the lake
  So that the stream's uploads stay small and the nightly backup has little new data to send

  Delta compacts a table's small files after every write. A file that has already grown past the small-file size is
  left alone, or every merge of a few rows would write the whole table to the lake again.

  Scenario: A merge of a few rows leaves a full-size file alone
    Given a table with one file past the small-file size
    When the stream merges 2 new rows into it 3 times
    Then the full-size file is still in the table
    And the table holds its first rows and the 6 merged rows
