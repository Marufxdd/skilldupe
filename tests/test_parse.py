from skilldupe.parse import parse_frontmatter


def test_basic_fields():
    fields = parse_frontmatter("---\nname: deploy\ndescription: Deploy the app\n---\n# Body")
    assert fields == {"name": "deploy", "description": "Deploy the app"}


def test_quoted_values():
    fields = parse_frontmatter('---\nname: "my-skill"\ndescription: \'Does things\'\n---\n')
    assert fields["name"] == "my-skill"
    assert fields["description"] == "Does things"


def test_folded_block_scalar():
    text = "---\nname: x\ndescription: >\n  Deploy the app\n  to production safely\n---\n"
    assert parse_frontmatter(text)["description"] == "Deploy the app to production safely"


def test_literal_block_scalar():
    text = "---\nname: x\ndescription: |\n  Line one\n  Line two\n---\n"
    assert parse_frontmatter(text)["description"] == "Line one\nLine two"


def test_wrapped_plain_scalar():
    text = "---\nname: x\ndescription: Deploy the app\n  to production\n---\n"
    assert parse_frontmatter(text)["description"] == "Deploy the app to production"


def test_missing_frontmatter():
    assert parse_frontmatter("# Just markdown\n\nNo frontmatter here.") == {}


def test_missing_fields_and_nested_junk():
    text = "---\nname: only-name\nmetadata:\n  version: 1\ntags: [a, b]\n---\n"
    fields = parse_frontmatter(text)
    assert fields["name"] == "only-name"
    assert "description" not in fields


def test_unterminated_frontmatter_does_not_crash():
    fields = parse_frontmatter("---\nname: x\ndescription: y\n")
    assert fields["name"] == "x"
