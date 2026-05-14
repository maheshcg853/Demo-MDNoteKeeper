#!/usr/bin/env python3
"""Unit tests for notes.py - Markdown Note Keeper."""

import os
import shutil
import tempfile
import unittest
from unittest.mock import patch
from io import StringIO

import notes


class TestNotesBase(unittest.TestCase):
    """Base test class that sets up a temporary notes directory."""

    def setUp(self):
        """Create a temporary directory for notes and patch NOTES_DIR."""
        self.test_dir = tempfile.mkdtemp()
        self.patcher = patch.object(notes, "NOTES_DIR", self.test_dir)
        self.patcher.start()

    def tearDown(self):
        """Remove the temporary directory and restore NOTES_DIR."""
        self.patcher.stop()
        shutil.rmtree(self.test_dir, ignore_errors=True)


class TestSanitizeFilename(TestNotesBase):
    """Tests for the sanitize_filename function."""

    def test_basic_string(self):
        """Test that a simple string passes through unchanged."""
        self.assertEqual(notes.sanitize_filename("hello"), "hello")

    def test_spaces_replaced_with_underscores(self):
        """Test that spaces are replaced with underscores."""
        self.assertEqual(notes.sanitize_filename("my note title"), "my_note_title")

    def test_special_characters_removed(self):
        """Test that special characters are stripped."""
        self.assertEqual(notes.sanitize_filename("hello!@#$%world"), "helloworld")

    def test_hyphens_and_underscores_preserved(self):
        """Test that hyphens and underscores are preserved."""
        self.assertEqual(notes.sanitize_filename("my-note_title"), "my-note_title")

    def test_empty_string(self):
        """Test that an empty string returns empty."""
        self.assertEqual(notes.sanitize_filename(""), "")


class TestGetNoteTitle(TestNotesBase):
    """Tests for the get_note_title function."""

    def test_extracts_markdown_title(self):
        """Test that the title is extracted from a markdown heading."""
        filepath = os.path.join(self.test_dir, "test_note.md")
        with open(filepath, "w") as f:
            f.write("# My Test Note\n\nSome content.\n")
        self.assertEqual(notes.get_note_title(filepath), "My Test Note")

    def test_returns_untitled_for_no_heading(self):
        """Test that 'Untitled' is returned when there is no heading."""
        filepath = os.path.join(self.test_dir, "test_note.md")
        with open(filepath, "w") as f:
            f.write("Just some content without a heading.\n")
        self.assertEqual(notes.get_note_title(filepath), "Untitled")

    def test_returns_untitled_for_missing_file(self):
        """Test that 'Untitled' is returned for a nonexistent file."""
        self.assertEqual(notes.get_note_title("/nonexistent/path.md"), "Untitled")


class TestCreateNote(TestNotesBase):
    """Tests for the create_note function."""

    def test_creates_note_file(self):
        """Test that create_note creates a markdown file in the notes directory."""
        with patch("sys.stdout", new_callable=StringIO):
            filename = notes.create_note("Test Note")
        self.assertTrue(filename.endswith(".md"))
        filepath = os.path.join(self.test_dir, filename)
        self.assertTrue(os.path.exists(filepath))

    def test_note_contains_title(self):
        """Test that the created note contains the title as a heading."""
        with patch("sys.stdout", new_callable=StringIO):
            filename = notes.create_note("My Title")
        filepath = os.path.join(self.test_dir, filename)
        with open(filepath, "r") as f:
            content = f.read()
        self.assertIn("# My Title", content)

    def test_note_contains_content(self):
        """Test that the created note includes the provided content."""
        with patch("sys.stdout", new_callable=StringIO):
            filename = notes.create_note("Title", "Body text here")
        filepath = os.path.join(self.test_dir, filename)
        with open(filepath, "r") as f:
            content = f.read()
        self.assertIn("Body text here", content)

    def test_note_filename_contains_sanitized_title(self):
        """Test that the filename contains the sanitized title."""
        with patch("sys.stdout", new_callable=StringIO):
            filename = notes.create_note("Hello World")
        self.assertIn("Hello_World", filename)

    def test_create_note_with_special_characters_in_title(self):
        """Test that creating a note with special characters works correctly."""
        title = "Meeting @Work! (2024) #notes"
        with patch("sys.stdout", new_callable=StringIO):
            filename = notes.create_note(title)
        # The file should be created successfully
        filepath = os.path.join(self.test_dir, filename)
        self.assertTrue(os.path.exists(filepath))
        # The file content should contain the original title as a heading
        with open(filepath, "r") as f:
            content = f.read()
        self.assertIn(f"# {title}", content)
        # The filename should be sanitized (special chars removed/replaced)
        self.assertIn("Meeting_Work_2024_notes", filename)
        for char in "@!()#":
            self.assertNotIn(char, filename)


class TestListNotes(TestNotesBase):
    """Tests for the list_notes function."""

    def test_empty_directory(self):
        """Test that list_notes reports no notes when directory is empty."""
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            notes.list_notes()
        self.assertIn("No notes found", mock_out.getvalue())

    def test_lists_existing_notes(self):
        """Test that list_notes shows notes that exist in the directory."""
        # Create a note file manually
        filepath = os.path.join(self.test_dir, "20240101_120000_test.md")
        with open(filepath, "w") as f:
            f.write("# Test Note\n\nContent.\n")
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            notes.list_notes()
        output = mock_out.getvalue()
        self.assertIn("Test Note", output)
        self.assertIn("2024-01-01", output)


class TestViewNote(TestNotesBase):
    """Tests for the view_note function."""

    def test_view_by_number(self):
        """Test viewing a note by its list number."""
        filepath = os.path.join(self.test_dir, "20240101_120000_test.md")
        with open(filepath, "w") as f:
            f.write("# Test Note\n\nHello world.\n")
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            notes.view_note("1")
        self.assertIn("Hello world", mock_out.getvalue())

    def test_view_by_filename(self):
        """Test viewing a note by its filename."""
        filename = "20240101_120000_test.md"
        filepath = os.path.join(self.test_dir, filename)
        with open(filepath, "w") as f:
            f.write("# Test Note\n\nContent here.\n")
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            notes.view_note(filename)
        self.assertIn("Content here", mock_out.getvalue())

    def test_view_invalid_number(self):
        """Test viewing with an invalid number shows an error."""
        filepath = os.path.join(self.test_dir, "20240101_120000_test.md")
        with open(filepath, "w") as f:
            f.write("# Test\n")
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            notes.view_note("99")
        self.assertIn("Invalid note number", mock_out.getvalue())


class TestDeleteNote(TestNotesBase):
    """Tests for the delete_note function."""

    def test_delete_by_number(self):
        """Test deleting a note by its list number."""
        filepath = os.path.join(self.test_dir, "20240101_120000_test.md")
        with open(filepath, "w") as f:
            f.write("# Test Note\n")
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            notes.delete_note("1")
        self.assertFalse(os.path.exists(filepath))
        self.assertIn("Deleted", mock_out.getvalue())

    def test_delete_nonexistent(self):
        """Test deleting a note that does not exist shows an error."""
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            notes.delete_note("nonexistent.md")
        output = mock_out.getvalue()
        self.assertTrue("No notes found" in output or "Note not found" in output)


class TestResolveNote(TestNotesBase):
    """Tests for the resolve_note function."""

    def test_resolve_by_number(self):
        """Test resolving a note by its list number."""
        filepath = os.path.join(self.test_dir, "20240101_120000_test.md")
        with open(filepath, "w") as f:
            f.write("# Test\n")
        with patch("sys.stdout", new_callable=StringIO):
            result = notes.resolve_note("1")
        self.assertEqual(result, filepath)

    def test_resolve_by_filename(self):
        """Test resolving a note by its filename."""
        filename = "20240101_120000_test.md"
        filepath = os.path.join(self.test_dir, filename)
        with open(filepath, "w") as f:
            f.write("# Test\n")
        with patch("sys.stdout", new_callable=StringIO):
            result = notes.resolve_note(filename)
        self.assertEqual(result, filepath)

    def test_resolve_invalid_returns_none(self):
        """Test that resolving a nonexistent note returns None."""
        filepath = os.path.join(self.test_dir, "20240101_120000_test.md")
        with open(filepath, "w") as f:
            f.write("# Test\n")
        with patch("sys.stdout", new_callable=StringIO):
            result = notes.resolve_note("99")
        self.assertIsNone(result)

    def test_resolve_empty_dir_returns_none(self):
        """Test that resolving in an empty directory returns None."""
        with patch("sys.stdout", new_callable=StringIO):
            result = notes.resolve_note("1")
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
